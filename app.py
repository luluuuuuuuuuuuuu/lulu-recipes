"""今天吃什么 · 在线版。"""
import base64
import random
from html import escape
import streamlit as st
from langchain.messages import HumanMessage
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="今天吃什么？", page_icon="🍳", layout="wide")
s = st.session_state
if "cook" not in s:
    s.cook = None
    s.food = ""
    s.index = 0
    s.batch = 0
    s.upload = 0

def html(t):
    st.markdown(t,unsafe_allow_html=True)

def choose(i):
    s.index = i

def surprise():
    choose(random.choice([i for i in range(len(s.menu.recipes)) if i != s.index]))

def reset():
    s.food = ""
    s.editing = False
    s.upload += 1
    s.pop("menu",None)
    s.cook = None

def remove_photo():
    s.upload += 1

def generate():
    from agent import build_recipe_agent, structured_qwen
    if s.cook is None:
        s.cook = build_recipe_agent()
    with st.spinner("正在搭配食材，整理做法…"):
        answer = s.cook.invoke({"messages":[HumanMessage(content=s.food.strip())]},
                               {"configurable":{"thread_id":"1"}})
        body = answer["messages"][-1].content
        result = structured_qwen.invoke("整理下列食谱，保留原有用量和来源，不得补造链接。若只是追问，recipes 返回空列表，reason 填追问内容。\n"+body)
        if result is None:
            st.warning("暂时没能整理成卡片，请再试一次。")
            return
        s.menu, s.original, s.index = result, s.food, 0
        s.batch += 1
        s.editing = False
        st.rerun()

from farm import theme
# Load the responsive stylesheet on each Streamlit rerun.
st.html(theme())

def edit_food():
    s.editing = True
    s.food = s.original

def back_to_menu():
    s.editing = False

show_menu = "menu" in s and not s.get("editing",False)
if not show_menu:
    html('<div class="mast"><div class="sign"><i class="pix heart"></i>今天吃什么？<small>LULU’S FARM</small></div></div>')
    with st.container(key="pantry"):
        html('<div class="headline"><i class="pix flower"></i>冰箱里有什么？<span class="spacer"></span><i class="pix tiny"></i></div>')
        with st.container(key="pick_photo"):
            photo=st.file_uploader("上传食材照片",type=["png","jpg","jpeg"],key=f"photo{s.upload}",label_visibility="collapsed")
        if photo:
            with st.container(key="photo_row"):
                x,change,y=st.columns([1,2,2],vertical_alignment="center")
                x.image(photo,width=76)
                change.button("重新选择",on_click=remove_photo,width="stretch")
                recognize=y.button("识别食材",width="stretch")
            if recognize:
                with st.spinner("正在看照片…"):
                    try:
                        from agent import qwen
                        msg=HumanMessage(content=[
                            {"type":"text","text":"只列出图中食材和数量，中文逗号分隔，无法确定的标待确认。"},
                            {"type":"image","base64":base64.b64encode(photo.getvalue()).decode(),"mime_type":photo.type}])
                        s.food=qwen.invoke([msg]).content
                    except Exception:
                        st.warning("照片识别失败，请检查模型连接或手动填写。")
        st.text_area("食材清单 · 可直接修改",label_visibility="collapsed",placeholder="直接写下食材，或上传照片识别。例如：两个鸡蛋、两个番茄",key="food",height=84)
        html('<div class="note">默认有油、盐、糖、生抽和水</div>')
        if st.button("确认食材，生成食谱 →",key="generate",type="primary",width="stretch"):
            if not s.food.strip():
                st.warning("先写下冰箱里的食材吧。")
            else:
                try:
                    generate()
                except Exception as exc:
                    st.error(f"生成失败（{type(exc).__name__}），请检查连接后重试。")
    
        if "menu" in s:
            st.button("返回上次菜单",on_click=back_to_menu,width="stretch")
else:
    with st.container(key="board"):
        with st.container(key="menu_header", horizontal=True, vertical_alignment="center"):
            html('<div class="mini"><i class="pix heart"></i>今日菜单</div>')
            st.button("修改食材",on_click=edit_food,key="edit_menu")
            st.button("新的一天",on_click=reset,key="reset_menu")
        recipes=s.menu.recipes
        if s.menu.reason:
            st.info(s.menu.reason)
        if not recipes:
            if not s.menu.reason:
                st.info("暂时没有合适的菜，补充食材再试试。")
            st.stop()
        left,right=st.columns([1,2.35], gap="medium")
        with left, st.container(key="choices"):
            html(f'<div class="menu-label">推荐菜品 · {len(recipes)} 道</div>')
            for i,dish in enumerate(recipes):
                st.button(f"{dish.recipe_name}\n{dish.cooking_time} 分钟 · {dish.difficulty}",
                          key=f"dish{i}",type="primary" if i==s.index else "secondary",
                          on_click=choose,args=(i,),width="stretch")
            if len(recipes)>1:
                st.button("帮我选",key="shuffle_menu",on_click=surprise)
        r=recipes[s.index]
        with right, st.container(key="detail"):
            html(f'<div class="recipe-title">{escape(r.recipe_name)}</div>'
                 f'<div class="recipe-meta">{r.servings} 人份　·　{escape(r.cooking_method)}　·　{r.cooking_time} 分钟</div>'
                 f'<div class="recipe-desc">{escape(r.description)}</div>')
            steps,prep,notes=st.tabs(["跟着做","食材用量","贴士与来源"])
            with prep:
                html("".join(f'<span class="chip">{escape(t.name)}　{t.quantity:g} {escape(t.unit)}</span>' for t in r.ingredients))
            with notes:
                for t in r.tips:
                    st.write("· "+t)
                for url in r.sources:
                    st.write(url)
                if not (r.tips or r.sources):
                    st.caption("这道菜没有额外贴士或链接。")
            with steps:
                key=f"step{s.batch}_{s.index}"
                n=len(r.steps)
                j=s.setdefault(key,0)
                if not n:
                    st.info("暂无步骤，请重新生成。")
                elif j==n:
                    st.success(f"开饭啦！{r.recipe_name} 已完成。")
                    if st.button("再做一次"):
                        s[key]=0
                        st.rerun()
                else:
                    t=r.steps[j]
                    meta=" · ".join(filter(None,[t.heat,f"{t.duration:g} 分钟" if t.duration else None]))
                    html(f'<div class="cook-step"><div class="cook-count">第 {j+1} / {n} 步　{escape(meta)}</div>'
                         f'<div class="cook-track"><span style="width:{(j+1)/n:.2%}"></span></div>'
                         f'<div class="cook-text">{escape(t.instruction)}</div></div>')
                    with st.container(key="step_nav",horizontal=True,vertical_alignment="center"):
                        if j and st.button("← 上一步",key="previous_step"):
                            s[key]-=1
                            st.rerun()
                        if st.button("完成，开饭！" if j+1==n else "下一步 →",type="primary",key="next_step"):
                            s[key]+=1
                            st.rerun()

"""今天吃什么 · 在线版。"""
import base64
import random
import re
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

def instruction_html(text):
    """Show bold step labels without treating model output as HTML."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text.strip()))

def recipe_heading(name):
    title = escape(name.strip())
    return re.sub(r"(?<=.)([（(][^（）()]{1,12}[）)])$", r'<span class="variation">\1</span>', title)

def dish_label(dish):
    name = re.sub(r"([\\*_`\[\]])", r"\\\1", " ".join(dish.recipe_name.split()))
    # Keep parenthetical variations together with the other secondary details.
    suffix = re.search(r"(?<=.)[（(]([^（）()]{1,12})[）)]$", name)
    details = f"{dish.cooking_time} 分钟 · {dish.difficulty}"
    if suffix:
        details += f" · {suffix[1]}"
        name = name[:suffix.start()].rstrip()
    return f"**{name}**  \n{details}"

def choose(i):
    s.index = i

def surprise():
    choose(random.choice([i for i in range(len(s.menu.recipes)) if i != s.index]))

def clear_notices():
    s.pop("question", None)
    s.pop("skipped", None)
    s.pop("photo_issue", None)

def split_food(text):
    confirmed, skipped = [], []
    for item in re.split(r"[,，、;；\n]+", text):
        item = item.strip()
        if not item:
            continue
        label, count = re.subn(r"待确认|不确定|无法确定|无法辨认|未识别|看不清", "", item)
        if count:
            skipped.append(label.strip(" ：:（）()【】[]？?。") or "部分食材")
        else:
            confirmed.append(item)
    return ("，".join(confirmed) if skipped else text.strip()), skipped

def notice(title, message):
    html(f'<div class="ticket" role="status"><strong>{escape(title)}</strong>'
         f'<div>{escape(message)}</div></div>')

def reset():
    clear_notices()
    load_rows("")
    s.editing = False
    s.upload += 1
    s.pop("menu",None)
    s.cook = None

def remove_photo():
    clear_notices()
    s.upload += 1

def generate(food, skip=False):
    from agent import build_recipe_agent, structured_qwen
    if skip or not s.get("question"):
        s.cook = None
    if s.cook is None:
        s.cook = build_recipe_agent()
    request = "本次完整食材清单（替代旧清单）：" + food
    if skip:
        request += "\n跳过所有含糊或缺少信息的食材，只用明确的食材直接做菜。"
    with st.spinner("正在搭配食材，整理做法…"):
        answer = s.cook.invoke({"messages":[HumanMessage(content=request)]},
                               {"configurable":{"thread_id":"1"}})
        body = answer["messages"][-1].content
        result = structured_qwen.invoke("整理下列食谱，保留原有用量和来源，不得补造链接。若只是追问，recipes 返回空列表，reason 填追问内容。\n"+body)
        if result is None:
            st.warning("暂时没能整理成卡片，请再试一次。")
            return
        if not result.recipes:
            s.question = result.reason or "请补充至少一种能做菜的食材。"
            st.rerun()
        clear_notices()
        s.menu, s.original, s.index = result, food, 0
        s.batch += 1
        s.editing = False
        st.rerun()

from farm import theme
from pantry import editor, load_rows, list_header
from photo_food import PHOTO_PROMPT, parse_photo
# Load the responsive stylesheet on each Streamlit rerun.
st.html(theme())

def edit_food():
    clear_notices()
    s.editing = True
    load_rows(s.original)

def back_to_menu():
    clear_notices()
    s.editing = False

show_menu = "menu" in s and not s.get("editing",False)
if not show_menu:
    html('<div class="mast"><div class="sign"><span>今天吃什么？</span><small>LULU’S FARM</small></div></div>')
    with st.container(key="pantry"):
        with st.container(key="photo_card"):
            html('<div class="headline"><i class="pantry-icon sleepy-cat" aria-hidden="true"></i>拍照识别<span class="spacer"></span><span class="optional">可跳过</span></div>')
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
                                {"type":"text","text":PHOTO_PROMPT},
                                {"type":"image","base64":base64.b64encode(photo.getvalue()).decode(),"mime_type":photo.type}])
                            food, skipped = parse_photo(qwen.invoke([msg]).content)
                            if food:
                                clear_notices()
                                load_rows(food)
                                s.skipped = skipped
                            else:
                                s.pop("skipped", None)
                                s.photo_issue = ("没认清食材种类" if skipped else "照片里没识别到明确的食材")
                        except Exception:
                            s.photo_issue = "照片识别失败，请稍后再试"
            if s.get("photo_issue"):
                notice(s.photo_issue, "请重新选择一张拍清食材的照片，或在下方手动填写。原清单未改动。")
            if s.get("skipped"):
                names = "、".join(s.skipped)
                hint = "可以直接生成，或在下方补上具体名称。" if s.food.strip() else "请在下方写出至少一种食材。"
                notice("有些食材没认清", f"已跳过「{names}」。{hint}")
        with st.container(key="food_card"):
            list_header()
            if s.get("question"):
                notice("请补充食材信息", s.question)
            editor()
            html('<div class="note">默认已有油、盐、糖、生抽和水</div>')
            label = "补充好了，重新生成 →" if s.get("question") else "确认食材，生成食谱 →"
            submit = st.button(label, key="generate", type="primary", width="stretch")
            skip = bool(s.get("question")) and st.button("跳过，直接生成", key="skip", width="stretch")
            if submit or skip:
                food, skipped = split_food(s.food)
                if not food:
                    st.warning("请先写下至少一种确定的食材。")
                else:
                    try:
                        generate(food, skip)
                    except Exception as exc:
                        st.error(f"生成失败（{type(exc).__name__}），请检查连接后重试。")

            if "menu" in s:
                st.button("返回上次菜单",on_click=back_to_menu,width="stretch")
else:
    with st.container(key="board"):
        with st.container(key="menu_header", horizontal=True, vertical_alignment="center"):
            html('<div class="mini"><i class="starfruit" aria-hidden="true"></i>今日菜单</div>')
            st.button("修改食材",on_click=edit_food,key="edit_menu")
            st.button("新的一天",on_click=reset,key="reset_menu")
        recipes=s.menu.recipes
        r=recipes[s.index]
        left,right=st.columns([1,2.12], gap="medium")
        with left, st.container(key="choices"):
            if len(recipes)>1:
                html(f'<div class="menu-label">推荐菜品 · {len(recipes)} 道</div>')
                for i,dish in enumerate(recipes):
                    st.button(dish_label(dish),
                              key=f"dish{i}",type="primary" if i==s.index else "secondary",
                              on_click=choose,args=(i,),width="stretch")
                st.button("帮我选",key="shuffle_menu",on_click=surprise,width="stretch")
            else:
                html(f'<div class="recipe-title">{recipe_heading(r.recipe_name)}</div>'
                     f'<div class="recipe-meta"><span>{r.servings} 人份</span><span>{escape(r.cooking_method)}</span>'
                     f'<span>{r.cooking_time} 分钟</span><span>{escape(r.difficulty)}</span></div>')
            if s.menu.reason:
                with st.expander("配餐说明"):
                    html(f'<div class="recipe-copy">{escape(s.menu.reason)}</div>')
        with right, st.container(key="detail"):
            if len(recipes)>1:
                html(f'<div class="recipe-title">{recipe_heading(r.recipe_name)}</div>'
                     f'<div class="recipe-meta"><span>{r.servings} 人份</span><span>{escape(r.cooking_method)}</span>'
                     f'<span>{r.cooking_time} 分钟</span></div>')
            with st.container(key="guide"):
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
                    badges = "".join(f'<span>{escape(value)}</span>' for value in
                                     (t.heat, f"{t.duration:g} 分钟" if t.duration else None) if value)
                    html(f'<div class="cook-step"><div class="cook-head">'
                         f'<strong>跟着做</strong><span class="cook-count">第 {j+1} / {n} 步</span>'
                         f'<div class="cook-badges">{badges}</div></div>'
                         f'<div class="cook-track" role="progressbar" aria-label="烹饪进度" '
                         f'aria-valuenow="{j+1}" aria-valuemin="0" aria-valuemax="{n}">'
                         f'<span style="width:{(j+1)/n:.2%}"></span></div>'
                         f'<div class="cook-text">{instruction_html(t.instruction)}</div></div>')
                    with st.container(key="step_nav",horizontal=True,vertical_alignment="center"):
                        if j and st.button("← 上一步",key="previous_step"):
                            s[key]-=1
                            st.rerun()
                        if st.button("完成，开饭！" if j+1==n else "下一步 →",type="primary",key="next_step"):
                            s[key]+=1
                            st.rerun()

            prep,notes,about=st.tabs(["食材用量","贴士与来源","菜品简介"])
            with prep:
                html("".join(f'<span class="recipe-copy chip">{escape(t.name)}　{t.quantity:g} {escape(t.unit)}</span>' for t in r.ingredients))
            with notes:
                if r.tips:
                    items = "".join(f"<li>{instruction_html(t)}</li>" for t in r.tips)
                    html(f'<ul class="recipe-copy recipe-tips">{items}</ul>')
                for url in r.sources:
                    st.write(url)
                if not (r.tips or r.sources):
                    html('<div class="recipe-copy">这道菜没有额外贴士或链接。</div>')
            with about:
                html(f'<div class="recipe-copy">{escape(r.description)}</div>')

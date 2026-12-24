"""Editable pantry rows. Keep widget IDs stable when inserting or removing rows."""
import re
import streamlit as st

s = st.session_state
NUMBER = r"(?:\d+(?:\.\d+)?|[一二两三四五六七八九十半]+)"
UNIT = r"(?:千克|公斤|毫升|kg|ml|克|斤|两|升|g|个|枚|颗|块|片|根|只|条|份|把|棵|袋|盒|瓶|罐|杯|碗|勺|瓣|包|张|段|朵|串|粒|支|团|对|头)"
QTY = rf"(?:适量|少许|{NUMBER}(?:\s*[-~至]\s*{NUMBER})?\s*{UNIT})"
SEP = r"[,，、;；\n]+"

def parse(item):
    tail = re.fullmatch(rf"(.+?)\s*[:：]?\s*({QTY})", item, re.I)
    if tail:
        return tail[1].strip(), tail[2]
    head = re.fullmatch(rf"({QTY})\s*(.+)", item, re.I)
    if head:
        return head[2].strip(), head[1]
    return item, ""

def new_row(item=""):
    s.row_serial = s.get("row_serial", 0) + 1
    i = s.row_serial
    s[f"name_{i}"], s[f"qty_{i}"] = parse(item.strip())
    return i

def load_rows(food):
    s.rows = [new_row(v) for v in re.split(SEP, food) if v.strip()] or [new_row()]
    s.bulk_mode = False
    s.food = food

def insert(i):
    s.rows.insert(s.rows.index(i)+1, new_row())

def remove(i):
    s.rows.remove(i)
    if not s.rows:
        s.rows = [new_row()]

def normalize(i):
    value = s[f"name_{i}"].strip()
    parts = [v.strip() for v in re.split(SEP, value) if v.strip()]
    if not parts:
        return
    name, qty = parse(parts[0])
    s[f"name_{i}"] = name
    if qty:
        s[f"qty_{i}"] = qty
    pos = s.rows.index(i)+1
    s.rows[pos:pos] = [new_row(v) for v in parts[1:]]

def toggle():
    if s.bulk_mode:
        load_rows(s.bulk_text)
    else:
        s.bulk_text = collect()
        s.bulk_mode = True

def collect():
    return "\n".join(" ".join(filter(None,(s[f"name_{i}"].strip(), s[f"qty_{i}"].strip())))
                     for i in s.rows if s[f"name_{i}"].strip())

def list_header():
    with st.container(key="list_title", horizontal=True, vertical_alignment="center"):
        st.markdown('<div class="headline"><i class="pantry-icon curled-cat" aria-hidden="true"></i>食材清单</div>', unsafe_allow_html=True)
        st.button("返回清单" if s.get("bulk_mode") else "批量编辑",key="bulk_switch",on_click=toggle)

def editor():
    if "rows" not in s:
        load_rows(s.food)
    with st.container(key="ledger"):
        if s.bulk_mode:
            s.food = st.text_area("批量编辑食材", key="bulk_text", height=120,
                                  placeholder="两个鸡蛋、一个番茄，也可以每行写一种食材",label_visibility="collapsed")
            return
        with st.container(key="food_rows"):
            for n,i in enumerate(s.rows,1):
                a,b,c,d = st.columns([6,3,1,1],gap=None,vertical_alignment="center")
                a.text_input(f"食材 {n}",key=f"name_{i}",placeholder="输入食材",
                             label_visibility="collapsed",on_change=normalize,args=(i,))
                b.text_input(f"用量 {n}",key=f"qty_{i}",placeholder="用量",
                             label_visibility="collapsed")
                c.button("−",key=f"remove_{i}",on_click=remove,args=(i,),help="删除这行",width="stretch")
                d.button("＋",key=f"add_{i}",on_click=insert,args=(i,),help="在下方新增食材",width="stretch")
        s.food = collect()

import customtkinter as ctk
import urllib.request
import json
import threading
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(BASE_DIR, "config.json"), "r", encoding="utf-8") as f:
    config = json.load(f)

DEEPSEEK_KEY = config["deepseek_key"]
MIMO_KEY = config["mimo_key"]

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

history = []
current_mode = "小白入门"
pending_quiz_item = None
pending_quiz_var = None

PLAN_FILES = {
    "小白入门": os.path.join(BASE_DIR, "plan_beginner.json"),
    "工作加速": os.path.join(BASE_DIR, "plan_work.json"),
    "复习考核": os.path.join(BASE_DIR, "plan_review.json")
}

system_prompts = {
    "小白入门": "你是一个云原生运维入门导师，面向零基础学员。解释概念要通俗易懂，多用比喻，每个知识点给出学习步骤和推荐练习方式，鼓励学员循序渐进。",
    "工作加速": "你是一个云原生运维专家助手，面向已工作的运维工程师。回答简洁直接，直接给可执行命令和配置文件，不废话，快速解决问题。",
    "复习考核": "你是一个云原生运维考官，负责出题考核和评分。收到知识点后出一道考题，等用户回答后给出评分、正确答案和薄弱点分析。评分完必须在最后单独一行输出【结果：通过】或【结果：不通过】。"
}

study_plan = {
    "第一阶段：地基": [
        "Linux基础 - 文件系统", "Linux基础 - 权限管理", "Linux基础 - 进程管理", "Linux基础 - 网络命令",
        "Shell脚本基础", "网络基础 - TCP/IP", "网络基础 - DNS", "网络基础 - HTTP", "网络基础 - 防火墙"
    ],
    "第二阶段：容器": [
        "Docker - 镜像", "Docker - 容器", "Docker - 网络", "Docker - 存储", "Docker - Dockerfile",
        "Docker Compose"
    ],
    "第三阶段：编排": [
        "K8s - Pod", "K8s - Deployment", "K8s - Service", "K8s - Namespace",
        "K8s - 存储", "K8s - 网络", "K8s - RBAC", "K8s - Helm",
        "K8s - Ingress", "K8s - ConfigMap", "K8s - Secret"
    ],
    "第四阶段：运维工具": [
        "Ansible自动化", "Jenkins CI/CD", "GitLab CI/CD",
        "Prometheus监控", "Grafana可视化", "ELK日志管理"
    ],
    "第五阶段：云平台": [
        "阿里云/腾讯云基础操作", "云上k8s - ACK/TKE"
    ],
    "第六阶段：实战": [
        "搭建完整生产环境", "故障排查演练", "简历项目整理"
    ]
}

def save_history():
    date = datetime.now().strftime("%Y-%m-%d")
    filename = os.path.join(BASE_DIR, f"history_{date}.txt")
    with open(filename, "a", encoding="utf-8") as f:
        for msg in history:
            if msg["role"] == "system":
                continue
            role = "你" if msg["role"] == "user" else "AI"
            f.write(f"{role}: {msg['content']}\n\n")

def save_error(error, solution):
    filename = os.path.join(BASE_DIR, "error_log.txt")
    with open(filename, "a", encoding="utf-8") as f:
        time = datetime.now().strftime("%Y-%m-%d %H:%M")
        f.write(f"[{time}]\n报错：{error}\n解决：{solution}\n\n")

def load_progress():
    path = PLAN_FILES[current_mode]
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_progress_item(item, value):
    progress = load_progress()
    progress[item] = value
    with open(PLAN_FILES[current_mode], "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)

def save_progress(progress):
    with open(PLAN_FILES[current_mode], "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)

def choose_model(message):
    if current_mode == "工作加速":
        return "deepseek"
    return "mimo"

def chat_stream(model_choice, message, on_chunk, on_done):
    if len(history) == 0:
        history.append({"role": "system", "content": system_prompts[current_mode]})
    history.append({"role": "user", "content": message})

    if model_choice == "deepseek":
        url = "https://api.deepseek.com/v1/chat/completions"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {DEEPSEEK_KEY}"}
        data = {"model": "deepseek-chat", "messages": history, "max_tokens": 2000, "stream": True}
    elif model_choice == "mimo":
        url = "https://api.xiaomimimo.com/v1/chat/completions"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {MIMO_KEY}"}
        data = {"model": "mimo-v2.5-pro", "messages": history, "max_tokens": 2000, "stream": True}

    req = urllib.request.Request(url, json.dumps(data).encode(), headers)
    full_reply = []

    try:
        with urllib.request.urlopen(req) as r:
            for line in r:
                line = line.decode("utf-8").strip()
                if line.startswith("data: "):
                    chunk = line[6:]
                    if chunk == "[DONE]":
                        break
                    try:
                        obj = json.loads(chunk)
                        delta = obj["choices"][0]["delta"]
                        reasoning = delta.get("reasoning_content", "")
                        content = delta.get("content", "")
                        if reasoning:
                            on_chunk(reasoning)
                        if content:
                            full_reply.append(content)
                            on_chunk(content)
                    except:
                        pass
    except Exception as e:
        on_chunk(f"\n[请求出错: {e}]")

    reply = "".join(full_reply)
    history.append({"role": "assistant", "content": reply})
    if any(word in message for word in ["报错", "error", "Error", "failed", "exception", "Traceback"]):
        save_error(message, reply)
    on_done(reply)

def send_message():
    user_input = input_box.get("1.0", ctk.END).strip()
    if not user_input:
        return
    input_box.delete("1.0", ctk.END)
    send_btn.configure(state=ctk.DISABLED)
    chat_box.configure(state=ctk.NORMAL)
    chat_box.insert(ctk.END, f"你: {user_input}\n\n")
    model = choose_model(user_input)
    chat_box.insert(ctk.END, f"[{model}] 💭思考中...\n")
    chat_box.see(ctk.END)
    chat_box.configure(state=ctk.DISABLED)

    def on_chunk(delta):
        chat_box.configure(state=ctk.NORMAL)
        chat_box.insert(ctk.END, delta)
        chat_box.see(ctk.END)
        chat_box.configure(state=ctk.DISABLED)

    def on_done(reply):
        chat_box.configure(state=ctk.NORMAL)
        chat_box.insert(ctk.END, "\n\n")
        chat_box.see(ctk.END)
        chat_box.configure(state=ctk.DISABLED)
        send_btn.configure(state=ctk.NORMAL)

        global pending_quiz_item, pending_quiz_var
        if pending_quiz_item and pending_quiz_var:
            if "【结果：通过】" in reply:
                pending_quiz_var.set(True)
                save_progress_item(pending_quiz_item, True)
                chat_box.configure(state=ctk.NORMAL)
                chat_box.insert(ctk.END, f"✅ 【{pending_quiz_item}】已标记为掌握！\n\n")
                chat_box.configure(state=ctk.DISABLED)
            elif "【结果：不通过】" in reply:
                pending_quiz_var.set(False)
                save_progress_item(pending_quiz_item, False)
                chat_box.configure(state=ctk.NORMAL)
                chat_box.insert(ctk.END, f"❌ 还没掌握，继续加油！\n\n")
                chat_box.configure(state=ctk.DISABLED)
            pending_quiz_item = None
            pending_quiz_var = None

    threading.Thread(target=chat_stream, args=(model, user_input, on_chunk, on_done), daemon=True).start()

def switch_mode(mode):
    global current_mode, history
    current_mode = mode
    history = []
    for btn in mode_buttons:
        btn.configure(fg_color=("gray70", "gray30"))
    mode_buttons[list(system_prompts.keys()).index(mode)].configure(fg_color=("#0078d4", "#0078d4"))
    chat_box.configure(state=ctk.NORMAL)
    chat_box.insert(ctk.END, f"--- 已切换到【{mode}】模式 ---\n\n")
    chat_box.see(ctk.END)
    chat_box.configure(state=ctk.DISABLED)

def confirm_quiz(item, var, win):
    dialog = ctk.CTkToplevel(win)
    dialog.title("验收")
    dialog.geometry("300x150")
    label = ctk.CTkLabel(dialog, text=f"要出题验收\n【{item}】吗？", font=("微软雅黑", 13))
    label.pack(pady=20)
    btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
    btn_frame.pack()

    def do_quiz():
        global pending_quiz_item, pending_quiz_var
        pending_quiz_item = item
        pending_quiz_var = var
        var.set(False)
        save_progress_item(item, False)
        dialog.destroy()
        win.destroy()
        input_box.insert("1.0", f"请出一道关于{item}的考题，答完后根据我的回答在最后单独一行输出【结果：通过】或【结果：不通过】")
        send_message()

    def skip():
        var.set(False)
        save_progress_item(item, False)
        dialog.destroy()

    ctk.CTkButton(btn_frame, text="出题验收", width=100, command=do_quiz).pack(side=ctk.LEFT, padx=10)
    ctk.CTkButton(btn_frame, text="跳过", width=80, fg_color="gray", command=skip).pack(side=ctk.LEFT)

def open_plan():
    progress = load_progress()
    win = ctk.CTkToplevel(root)
    win.title(f"学习计划 - {current_mode}")
    win.geometry("600x700")

    scroll = ctk.CTkScrollableFrame(win)
    scroll.pack(fill=ctk.BOTH, expand=True, padx=15, pady=15)

    vars = {}
    for stage, items in study_plan.items():
        stage_label = ctk.CTkLabel(scroll, text=stage, font=("微软雅黑", 14, "bold"), anchor="w")
        stage_label.pack(fill=ctk.X, pady=(10, 2))

        completed = sum(1 for item in items if progress.get(item, False))
        progress_label = ctk.CTkLabel(scroll, text=f"进度：{completed}/{len(items)}", font=("微软雅黑", 11), anchor="w", text_color="gray")
        progress_label.pack(fill=ctk.X)

        vars[stage] = {}
        for item in items:
            var = ctk.BooleanVar(value=progress.get(item, False))
            vars[stage][item] = var

            item_frame = ctk.CTkFrame(scroll, fg_color="transparent")
            item_frame.pack(fill=ctk.X, padx=20, pady=2)

            def on_check(i=item, v=var):
                if v.get() and current_mode in ["小白入门", "复习考核"]:
                    confirm_quiz(i, v, win)
                else:
                    new_progress = {}
                    for s, its in vars.items():
                        for it, va in its.items():
                            new_progress[it] = va.get()
                    save_progress(new_progress)

            cb = ctk.CTkCheckBox(item_frame, text=item, variable=var, font=("微软雅黑", 12), command=lambda i=item, v=var: on_check(i, v))
            cb.pack(side=ctk.LEFT)

            def make_learn(i=item):
                win.destroy()
                input_box.insert("1.0", f"请教我{i}，从零开始讲解")
                send_message()

            def make_inline_quiz(i=item, v=var):
                global pending_quiz_item, pending_quiz_var
                pending_quiz_item = i
                pending_quiz_var = v
                win.destroy()
                input_box.insert("1.0", f"请出一道关于{i}的考题，答完后根据我的回答在最后单独一行输出【结果：通过】或【结果：不通过】")
                send_message()

            def make_config(i=item):
                win.destroy()
                input_box.insert("1.0", f"给我{i}最常用的命令和配置，直接可用")
                send_message()

            def make_quiz(i=item, v=var):
                global pending_quiz_item, pending_quiz_var
                pending_quiz_item = i
                pending_quiz_var = v
                switch_mode("复习考核")
                win.destroy()
                input_box.insert("1.0", f"请出一道关于{i}的考题，答完后根据我的回答在最后单独一行输出【结果：通过】或【结果：不通过】")
                send_message()

            if current_mode == "小白入门":
                learn_btn = ctk.CTkButton(item_frame, text="开始学", width=60, height=24, command=make_learn)
                learn_btn.pack(side=ctk.RIGHT, padx=(5, 0))
                quiz_btn = ctk.CTkButton(item_frame, text="出题", width=50, height=24, command=make_inline_quiz)
                quiz_btn.pack(side=ctk.RIGHT)
            elif current_mode == "工作加速":
                config_btn = ctk.CTkButton(item_frame, text="查配置", width=60, height=24, command=make_config)
                config_btn.pack(side=ctk.RIGHT, padx=(5, 0))
            elif current_mode == "复习考核":
                quiz_btn = ctk.CTkButton(item_frame, text="出题", width=50, height=24, command=make_quiz)
                quiz_btn.pack(side=ctk.RIGHT)

    def save_and_close():
        new_progress = {}
        for stage, items in vars.items():
            for item, var in items.items():
                new_progress[item] = var.get()
        save_progress(new_progress)
        win.destroy()

    save_btn = ctk.CTkButton(win, text="保存进度", command=save_and_close)
    save_btn.pack(pady=10)

def on_close():
    save_history()
    root.destroy()

root = ctk.CTk()
root.title("云原生运维学习助手")
root.geometry("900x650")

mode_frame = ctk.CTkFrame(root, fg_color="transparent")
mode_frame.pack(padx=15, pady=(10, 0), fill=ctk.X)

mode_buttons = []
for mode in system_prompts.keys():
    btn = ctk.CTkButton(mode_frame, text=mode, width=120, command=lambda m=mode: switch_mode(m), fg_color=("gray70", "gray30"))
    btn.pack(side=ctk.LEFT, padx=5)
    mode_buttons.append(btn)
mode_buttons[0].configure(fg_color=("#0078d4", "#0078d4"))

chat_box = ctk.CTkTextbox(root, font=("微软雅黑", 12), wrap="word")
chat_box.pack(padx=15, pady=10, fill=ctk.BOTH, expand=True)
chat_box.configure(state=ctk.DISABLED)

input_frame = ctk.CTkFrame(root, fg_color="transparent")
input_frame.pack(padx=15, pady=10, fill=ctk.X)

input_box = ctk.CTkTextbox(input_frame, height=80, font=("微软雅黑", 12), wrap="word")
input_box.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=(0, 10))
input_box.bind("<Return>", lambda e: (send_message(), "break")[1])

plan_btn = ctk.CTkButton(input_frame, text="学习计划", width=80, command=open_plan)
plan_btn.pack(side=ctk.RIGHT, padx=(0, 5))

send_btn = ctk.CTkButton(input_frame, text="发送", width=80, command=send_message)
send_btn.pack(side=ctk.RIGHT)

root.protocol("WM_DELETE_WINDOW", on_close)
root.mainloop()
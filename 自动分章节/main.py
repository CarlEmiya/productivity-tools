import tkinter as tk
from tkinter import filedialog
import os
from tkinterdnd2 import DND_FILES, TkinterDnD

def insert_chapters(text):
    chapter_num = 1
    result = ""
    for i in range(0, len(text), 3000):
        if i > 0:
            result += f"\n第{chapter_num}章\n"
            chapter_num += 1
        result += text[i:i + 3000]
    return result

def upload_file():
    file_path = filedialog.askopenfilename()
    if file_path:
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            new_content = insert_chapters(content)
            output_file_path = os.path.splitext(file_path)[0] + "_new.txt"
            with open(output_file_path, 'w', encoding='utf-8') as output_file:
                output_file.write(new_content)
            status_label.config(text=f"处理完成，新文件保存为 {output_file_path}")
        except Exception as e:
            status_label.config(text=f"处理文件时出错: {e}")

def handle_drop(event):
    file_path = event.data
    if file_path:
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            new_content = insert_chapters(content)
            output_file_path = os.path.splitext(file_path)[0] + "_new2.txt"
            with open(output_file_path, 'w', encoding='utf-8') as output_file:
                output_file.write(new_content)
            status_label.config(text=f"处理完成，新文件保存为 {output_file_path}")
        except Exception as e:
            status_label.config(text=f"处理文件时出错: {e}")

# 创建主窗口
root = TkinterDnD.Tk()
root.title("文件上传并插入章节")

# 创建上传按钮
upload_button = tk.Button(root, text="上传文件", command=upload_file)
upload_button.pack(pady=20)

# 创建状态标签
status_label = tk.Label(root, text="等待上传文件...")
status_label.pack(pady=10)

# 绑定拖放事件
root.drop_target_register(DND_FILES)
root.dnd_bind('<<Drop>>', handle_drop)

# 运行主循环
root.mainloop()
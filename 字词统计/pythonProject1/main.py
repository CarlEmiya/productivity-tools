import tkinter as tk
from tkinter import filedialog, messagebox
import tkinter.ttk as ttk
import os


def count_words_and_characters(text):
    words = text.split()
    word_count = len(words)
    char_count = len(text.replace(" ", ""))
    return word_count, char_count


def count_from_input():
    input_text = input_text_area.get("1.0", tk.END).strip()
    word_count, char_count = count_words_and_characters(input_text)
    result_label.config(text=f"单词数: {word_count}, 字符数: {char_count}")


def count_from_file():
    file_path = filedialog.askopenfilename()
    if file_path:
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
            word_count, char_count = count_words_and_characters(text)
            result_label.config(text=f"单词数: {word_count}, 字符数: {char_count}")
        except Exception as e:
            messagebox.showerror("错误", f"读取文件时出错: {e}")
    else:
        messagebox.showwarning("警告", "未选择文件。")


root = tk.Tk()
root.title("单词和字数统计程序")
root.geometry("600x400")
root.configure(bg="#f0f0f0")

# 样式设置
style = ttk.Style()
style.theme_use('clam')
style.configure("TButton", background="#007BFF", foreground="white", font=("Arial", 14))
style.map("TButton",
          background=[('active', '#0056b3')])
style.configure("TLabel", background="#f0f0f0", font=("Arial", 14))

# 输入文本区域及滚动条
frame = tk.Frame(root)
frame.pack(pady=20)

input_text_area = tk.Text(frame, height=10, width=60, font=("Arial", 14))
input_text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

scrollbar = tk.Scrollbar(frame, command=input_text_area.yview)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
input_text_area.config(yscrollcommand=scrollbar.set)

# 统计按钮
input_count_button = ttk.Button(root, text="统计输入区内容", command=count_from_input)
input_count_button.pack(pady=10)

file_count_button = ttk.Button(root, text="从文件统计", command=count_from_file)
file_count_button.pack(pady=10)

# 结果显示标签
result_label = ttk.Label(root, text="")
result_label.pack(pady=20)

root.mainloop()

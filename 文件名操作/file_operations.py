import os
import tkinter as tk
from tkinter import filedialog, simpledialog
import pyperclip
from tkinter import ttk
import threading
import time


def show_toast(root, message, duration=3000):
    toast = tk.Toplevel(root)
    toast.attributes("-topmost", True)
    toast.overrideredirect(True)
    toast.geometry("+{}+{}".format(root.winfo_rootx() + root.winfo_width() // 2 - 100,
                                   root.winfo_rooty() + root.winfo_height() - 50))
    toast_frame = ttk.Frame(toast, padding="10", style="Toast.TFrame")
    toast_frame.pack()
    toast_label = ttk.Label(toast_frame, text=message, style="Toast.TLabel")
    toast_label.pack()

    def fade_away():
        alpha = 1.0
        while alpha > 0:
            alpha -= 0.05
            toast.attributes("-alpha", alpha)
            time.sleep(0.05)
        toast.destroy()

    threading.Thread(target=fade_away).start()
    toast.after(duration, fade_away)


def select_folder(entry):
    folder = filedialog.askdirectory()
    if folder:
        entry.delete(0, tk.END)
        entry.insert(0, folder)


def rename_files(folder_entry, prefix_entry, root):
    folder = folder_entry.get()
    prefix = prefix_entry.get()
    if not folder or not prefix:
        show_toast(root, "请选择文件夹并输入文件名前缀！")
        return
    failed_files = []
    try:
        files = os.listdir(folder)
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv']
        video_files = [f for f in files if any(
            f.lower().endswith(ext) for ext in video_extensions)]
        for i, file in enumerate(video_files, start=1):
            old_path = os.path.join(folder, file)
            file_ext = os.path.splitext(file)[1]
            new_index = i
            while True:
                new_name = f"{prefix}{new_index}{file_ext}"
                new_path = os.path.join(folder, new_name)
                if not os.path.exists(new_path):
                    try:
                        os.rename(old_path, new_path)
                        break
                    except Exception as e:
                        failed_files.append((file, str(e)))
                        break
                new_index += 1

        if failed_files:
            failed_message = "以下文件重命名失败：\n"
            for file, error in failed_files:
                failed_message += f"{file}: {error}\n"
            show_toast(root, failed_message)
        else:
            show_toast(root, "文件重命名完成！")
    except Exception as e:
        show_toast(root, f"重命名过程中出现错误：{str(e)}")


def show_rename_window(root):
    rename_window = tk.Toplevel(root)
    rename_window.title("视频批量重命名")
    rename_window.geometry("400x350")
    style = ttk.Style()
    style.theme_use('clam')
    style.configure("TLabel", font=("宋体", 12), foreground="#333333", padding=5)
    style.configure("TButton", font=("宋体", 12), background="#007BFF", foreground="white",
                    padding=10)
    style.map("TButton", background=[('active', '#0056b3')])
    style.configure("TEntry", font=("宋体", 12), padding=5)
    style.configure("TCheckbutton", font=("宋体", 12), padding=5)

    # 选择文件夹部分
    folder_label = ttk.Label(rename_window, text="选择文件夹:")
    folder_label.pack(pady=10)

    folder_entry = ttk.Entry(rename_window, width=30)
    folder_entry.pack(pady=5)

    select_button = ttk.Button(rename_window, text="选择文件夹",
                               command=lambda: select_folder(folder_entry))
    select_button.pack(pady=10)

    # 输入文件名前缀部分
    prefix_label = ttk.Label(rename_window, text="输入文件名前缀:")
    prefix_label.pack(pady=10)

    prefix_entry = ttk.Entry(rename_window, width=30)
    prefix_entry.pack(pady=5)

    # 重命名按钮
    rename_button = ttk.Button(rename_window, text="开始重命名",
                               command=lambda: rename_files(folder_entry, prefix_entry, rename_window))
    rename_button.pack(pady=20)


def get_file_names(result_text, with_extension_var, with_numbering_var, start_number_entry, root):
    folder = filedialog.askdirectory()
    if not folder:
        return
    with_extension = with_extension_var.get()
    with_numbering = with_numbering_var.get()
    start_number = int(start_number_entry.get()) if with_numbering else 0

    file_names = []
    for file in os.listdir(folder):
        if not with_extension:
            file = os.path.splitext(file)[0]
        file_names.append(file)

    result = ""
    for i, name in enumerate(file_names, start=start_number):
        if with_numbering:
            result += f"{i}. {name}\n"
        else:
            result += f"{name}\n"

    result_text.delete(1.0, tk.END)
    result_text.insert(tk.END, result)


def copy_result(result_text, root):
    result = result_text.get(1.0, tk.END).strip()
    pyperclip.copy(result)
    show_toast(root, "结果已复制到剪贴板！")


def export_to_txt(result_text, root):
    result = result_text.get(1.0, tk.END).strip()
    file_path = filedialog.asksaveasfilename(defaultextension=".txt",
                                             filetypes=[("Text files", "*.txt")])
    if file_path:
        try:
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(result)
            show_toast(root, "结果已导出为 TXT 文件！")
        except Exception as e:
            show_toast(root, f"导出文件时出现错误：{str(e)}")


def show_get_names_window(root):
    get_names_window = tk.Toplevel(root)
    get_names_window.title("获取文件名字")
    get_names_window.geometry("400x600")
    style = ttk.Style()
    style.theme_use('clam')
    style.configure("TLabel", font=("宋体", 12), foreground="#333333", padding=5)
    style.configure("TButton", font=("宋体", 12), background="#007BFF", foreground="white",
                    padding=10)
    style.map("TButton", background=[('active', '#0056b3')])
    style.configure("TEntry", font=("宋体", 12), padding=5)
    style.configure("Toast.TFrame", background="#333333")
    style.configure("Toast.TLabel", background="#333333", foreground="white", font=("宋体", 10))

    # 自定义复选框样式
    style.layout('CustomCheckbutton', [
        ('Checkbutton.padding', {
            'children': [
                ('Checkbutton.indicator', {'side': 'left', 'sticky': ''}),
                ('Checkbutton.label', {'side': 'right', 'sticky': ''})
            ],
            'sticky': 'nswe'
        })
    ])
    style.map('CustomCheckbutton',
              indicatorbackground=[('selected', '#007BFF'), ('!selected', 'white')],
              indicatormargin=[('selected', 0), ('!selected', 0)],
              indicatorforeground=[('selected', 'white'), ('!selected', 'white')],
              indicatortext=[('selected', '✓'), ('!selected', '')])

    # 选项部分
    with_extension_var = tk.BooleanVar()
    with_extension_var.set(True)
    with_extension_checkbox = ttk.Checkbutton(get_names_window, text="带后缀", variable=with_extension_var,
                                              style='CustomCheckbutton')
    with_extension_checkbox.pack(pady=5)

    with_numbering_var = tk.BooleanVar()
    with_numbering_var.set(False)
    with_numbering_checkbox = ttk.Checkbutton(get_names_window, text="加前置序号", variable=with_numbering_var,
                                              style='CustomCheckbutton')
    with_numbering_checkbox.pack(pady=5)

    start_number_label = ttk.Label(get_names_window, text="初始序号:")
    start_number_label.pack(pady=5)
    start_number_entry = ttk.Entry(get_names_window, width=10)
    start_number_entry.insert(0, "1")
    start_number_entry.pack(pady=5)

    # 结果提示
    result_label = ttk.Label(get_names_window, text="结果：")
    result_label.pack(pady=5)

    # 结果显示部分
    result_text = tk.Text(get_names_window, height=10, width=30, font=("宋体", 12))
    result_text.pack(pady=10)

    # 获取文件名字按钮
    get_names_button = ttk.Button(get_names_window, text="选择文件夹获取文件名字",
                                  command=lambda: get_file_names(result_text, with_extension_var,
                                                                 with_numbering_var, start_number_entry,
                                                                 get_names_window))
    get_names_button.pack(pady=20)

    # 复制和导出按钮
    copy_button = ttk.Button(get_names_window, text="复制结果",
                             command=lambda: copy_result(result_text, get_names_window))
    copy_button.pack(pady=5)

    export_button = ttk.Button(get_names_window, text="导出为 TXT 文件",
                               command=lambda: export_to_txt(result_text, get_names_window))
    export_button.pack(pady=20)


root = tk.Tk()
root.title("文件操作工具")
root.geometry("300x200")
style = ttk.Style()
style.theme_use('clam')
style.configure("TButton", font=("宋体", 12), background="#007BFF", foreground="white",
                padding=10)
style.map("TButton", background=[('active', '#0056b3')])

# 视频批量重命名按钮
rename_button = ttk.Button(root, text="视频批量重命名", command=lambda: show_rename_window(root))
rename_button.pack(pady=20)

# 获取文件名字按钮
get_names_button = ttk.Button(root, text="获取文件名字", command=lambda: show_get_names_window(root))
get_names_button.pack(pady=20)

root.mainloop()
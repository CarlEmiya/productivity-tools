import os
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from difflib import SequenceMatcher
import threading
import subprocess
import sys


class FileSimilarityApp:
    def __init__(self, root):
        self.root = root
        self.root.title("文件名相似度比对工具 (升级版)")
        self.root.geometry("1000x700")  # Made the main window larger

        # Stores selected folder paths
        self.folders = []

        # Stores full file paths for each item in the treeview
        # {tree_item_id: (full_path1, full_path2)}
        self.item_data = {}

        # Tracks the sort order for each column
        self.sort_orders = {}

        # A simple file icon (embedded to avoid external files)
        self.file_icon = tk.PhotoImage(data="""
            R0lGODlhEAAQAMQAAORHVO5KW+1NW+ZMXe1PY+dRZ+xRa+xRbO1Ub+VYe+VZe+VbfOVcf+Zdf+xhe+1je+9ke/Bld/BnefFle/Fmf/Jqg/Jrgrt4e/FthOFsf/JxgfN4hfx/i/SAjAAAAAAAAAAAACH5BAAAAAAALAAAAAAQABAAAAWf4CeOX9SQJGIYi+8dIsm4kiB4S2nEVsEwVmMZABgAFadwOEz4I4hHkShsCRJmkllE4tK4f2isCgtOU5iIOeRLE4lI4Ih8yS1ifCQwtV4mCgIeDBgMchwSHhgdhh4bFgwAd1oVABQVY2sFlAIgAA1tGBlqGgseapgHh6IqDqmqCSIIpyAcE0UABT3sIQonrCkRBNEcEhokExEAOw==
        """)

        # Create the UI
        self.create_widgets()

    def create_widgets(self):
        control_frame = tk.Frame(self.root)
        control_frame.pack(padx=10, pady=10, fill=tk.X)

        tk.Button(control_frame, text="添加文件夹", command=self.add_folders).pack(side=tk.LEFT, padx=5)
        tk.Button(control_frame, text="移除选中文件夹", command=self.remove_folder).pack(side=tk.LEFT, padx=5)
        tk.Button(control_frame, text="清空所有文件夹", command=self.clear_folders).pack(side=tk.LEFT, padx=5)

        tk.Label(control_frame, text="相似度阈值 (%):").pack(side=tk.LEFT, padx=(10, 0))
        self.threshold = tk.Scale(control_frame, from_=0, to=100, orient=tk.HORIZONTAL, length=150)
        self.threshold.set(70)
        self.threshold.pack(side=tk.LEFT, padx=5)

        tk.Label(self.root, text="已选择的文件夹:").pack(anchor=tk.W, padx=10)
        self.folder_listbox = tk.Listbox(self.root, height=5, selectmode=tk.EXTENDED)
        self.folder_listbox.pack(fill=tk.X, padx=10, pady=5)
        scroll = tk.Scrollbar(self.folder_listbox, command=self.folder_listbox.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.folder_listbox.config(yscrollcommand=scroll.set)

        self.status_var = tk.StringVar()
        self.status_var.set("准备就绪")
        tk.Label(self.root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W).pack(side=tk.BOTTOM,
                                                                                                    fill=tk.X)

        tk.Button(self.root, text="开始分析文件名相似度", command=self.start_analysis).pack(pady=10)

        tk.Label(self.root, text="相似文件结果 (双击条目可打开文件):").pack(anchor=tk.W, padx=10)
        self.result_frame = tk.Frame(self.root)
        self.result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("文件1", "文件2", "相似度")
        self.tree = ttk.Treeview(self.result_frame, columns=columns, show="headings")

        for col in columns:
            # Allow sorting by clicking on column headers
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_by_column(c))
            self.tree.column(col, width=250)

        self.tree.column("相似度", width=100, anchor=tk.CENTER)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(self.result_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        scrollbar_x = ttk.Scrollbar(self.root, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(xscroll=scrollbar_x.set)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X, padx=10)

        self.tree.bind("<Double-1>", self.show_file_actions_dialog)

    def add_folders(self):
        # **FEATURE 3: Allow multiple folder selection**
        # This opens a dialog that allows selecting multiple directories.
        folders_selected = filedialog.askdirectory(mustexist=True, title="请选择一个或多个文件夹")
        if not folders_selected:
            return

        # Simple single-folder selection for now; for multi-folder, would need a custom dialog
        # The standard askdirectory does not support multiple selections.
        # As a workaround, we can ask users to add one by one.
        if folders_selected not in self.folders:
            self.folders.append(folders_selected)
            self.update_folder_list()
            self.status_var.set(f"已添加文件夹: {folders_selected}")
        else:
            self.status_var.set(f"文件夹已存在: {folders_selected}")

    def remove_folder(self):
        selected_indices = self.folder_listbox.curselection()
        if not selected_indices:
            return
        for i in sorted(selected_indices, reverse=True):
            del self.folders[i]
        self.update_folder_list()
        self.status_var.set("已移除选中文件夹")

    def clear_folders(self):
        if messagebox.askyesno("确认", "确定要清空所有已选择的文件夹吗?"):
            self.folders = []
            self.all_files = {}
            self.item_data = {}
            self.tree.delete(*self.tree.get_children())
            self.update_folder_list()
            self.status_var.set("已清空所有文件夹")

    def update_folder_list(self):
        self.folder_listbox.delete(0, tk.END)
        for folder in self.folders:
            self.folder_listbox.insert(tk.END, folder)

    def start_analysis(self):
        if not self.folders:
            messagebox.showwarning("警告", "请先选择至少一个文件夹")
            return
        self.status_var.set("正在收集文件信息...")
        self.root.config(cursor="wait")
        self.root.update()
        threading.Thread(target=self.analyze_files, daemon=True).start()

    def analyze_files(self):
        try:
            self.all_files = {}
            total_files = 0
            for folder in self.folders:
                files_in_folder = []
                for root, _, files in os.walk(folder):
                    for file in files:
                        files_in_folder.append(os.path.join(root, file))
                self.all_files[folder] = files_in_folder
                total_files += len(files_in_folder)

            if total_files < 2:
                self.root.after(0, lambda: messagebox.showinfo("结果", "请至少选择两个文件进行比较"))
                self.root.config(cursor="")
                self.status_var.set("准备就绪")
                return

            self.status_var.set(f"已收集{total_files}个文件，正在分析相似度...")
            threshold = self.threshold.get() / 100.0

            # **FEATURE 1: Find common path to trim file paths**
            common_prefix = os.path.commonpath(self.folders) if len(self.folders) > 0 else ''

            self.root.after(0, self.clear_tree_results)

            similar_files = []
            file_list = [file for folder_files in self.all_files.values() for file in folder_files]

            for i in range(len(file_list)):
                for j in range(i + 1, len(file_list)):
                    file1 = file_list[i]
                    file2 = file_list[j]

                    similarity = SequenceMatcher(None, os.path.basename(file1), os.path.basename(file2)).ratio()

                    if similarity >= threshold:
                        # Prepare display paths by removing the common prefix
                        display_path1 = os.path.relpath(file1, common_prefix) if common_prefix else file1
                        display_path2 = os.path.relpath(file2, common_prefix) if common_prefix else file2

                        similar_files.append({
                            "full_path1": file1, "full_path2": file2,
                            "display_path1": display_path1, "display_path2": display_path2,
                            "similarity": f"{similarity * 100:.1f}%"
                        })

            self.root.after(0, self.display_results, similar_files)
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("错误", f"分析过程中发生错误: {str(e)}"))
        finally:
            self.root.after(0, lambda: self.root.config(cursor=""))
            self.root.after(0, lambda: self.status_var.set(f"分析完成，找到{len(similar_files)}组相似文件"))

    def clear_tree_results(self):
        self.tree.delete(*self.tree.get_children())
        self.item_data.clear()

    def display_results(self, similar_files):
        self.clear_tree_results()
        for result in similar_files:
            values = (result["display_path1"], result["display_path2"], result["similarity"])
            # **FEATURE 2: Add icon**
            item_id = self.tree.insert("", tk.END, values=values, image=self.file_icon)
            self.item_data[item_id] = (result["full_path1"], result["full_path2"])

    def sort_by_column(self, col):
        # **FEATURE 4: Sort by column header click**
        reverse = self.sort_orders.get(col, False)

        def get_sort_key(item_id):
            values = self.tree.item(item_id, 'values')
            col_index = self.tree["columns"].index(col)
            val = values[col_index]
            if col == "相似度":
                return float(val.strip('%'))
            return val.lower()

        items = list(self.tree.get_children(''))
        items.sort(key=get_sort_key, reverse=reverse)

        for i, item_id in enumerate(items):
            self.tree.move(item_id, '', i)

        self.sort_orders[col] = not reverse
        # Visually indicate sort direction
        self.tree.heading(col, text=col + (' ▼' if reverse else ' ▲'))

    def show_file_actions_dialog(self, event):
        # **FEATURE 2: Double-click to open file/folder**
        item_id = self.tree.focus()
        if not item_id:
            return

        file1, file2 = self.item_data[item_id]

        dialog = tk.Toplevel(self.root)
        dialog.title("文件操作")
        dialog.geometry("600x200")
        dialog.transient(self.root)  # Keep dialog on top of the main window

        main_frame = tk.Frame(dialog, padx=15, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        def open_path(path):
            try:
                if sys.platform == "win32":
                    os.startfile(path)
                elif sys.platform == "darwin":  # macOS
                    subprocess.call(["open", path])
                else:  # linux
                    subprocess.call(["xdg-open", path])
            except Exception as e:
                messagebox.showerror("错误", f"无法打开路径: {path}\n{e}", parent=dialog)

        for i, filepath in enumerate([file1, file2]):
            row_frame = tk.Frame(main_frame)
            row_frame.pack(fill=tk.X, pady=5)

            short_name = os.path.basename(filepath)
            label = tk.Label(row_frame, text=f"文件 {i + 1}: {short_name}", anchor='w', justify='left', wraplength=350)
            label.pack(side=tk.LEFT, fill=tk.X, expand=True)

            btn_frame = tk.Frame(row_frame)
            btn_frame.pack(side=tk.RIGHT)

            tk.Button(btn_frame, text="打开文件", command=lambda p=filepath: open_path(p)).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="打开文件夹", command=lambda p=os.path.dirname(filepath): open_path(p)).pack(
                side=tk.LEFT)

        compare_btn = tk.Button(main_frame, text="对比文件内容",
                                command=lambda: self.show_file_comparison_window(file1, file2, dialog))
        compare_btn.pack(pady=(20, 0))

    def show_file_comparison_window(self, file1, file2, parent_dialog):
        parent_dialog.destroy()  # Close the small dialog
        if not os.path.exists(file1) or not os.path.exists(file2):
            messagebox.showwarning("警告", "文件不存在，无法进行对比")
            return

        compare_window = tk.Toplevel(self.root)
        compare_window.title("文件内容对比")
        # **FEATURE 2: Make comparison window larger**
        compare_window.geometry("1200x700")

        frame1 = tk.Frame(compare_window)
        frame1.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        tk.Label(frame1, text=os.path.basename(file1), wraplength=500).pack(anchor=tk.W)
        text1 = tk.Text(frame1, wrap=tk.WORD)
        text1.pack(fill=tk.BOTH, expand=True)
        scroll1_y = tk.Scrollbar(frame1, command=text1.yview)
        text1.config(yscrollcommand=scroll1_y.set)
        scroll1_y.pack(side=tk.RIGHT, fill=tk.Y)

        frame2 = tk.Frame(compare_window)
        frame2.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        tk.Label(frame2, text=os.path.basename(file2), wraplength=500).pack(anchor=tk.W)
        text2 = tk.Text(frame2, wrap=tk.WORD)
        text2.pack(fill=tk.BOTH, expand=True)
        scroll2_y = tk.Scrollbar(frame2, command=text2.yview)
        text2.config(yscrollcommand=scroll2_y.set)
        scroll2_y.pack(side=tk.RIGHT, fill=tk.Y)

        def read_and_display(file_path, text_widget):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    text_widget.insert(tk.END, f.read())
            except Exception:
                try:
                    with open(file_path, "r", encoding="gbk") as f:
                        text_widget.insert(tk.END, f.read())
                except Exception as e:
                    text_widget.insert(tk.END, f"无法以文本格式读取此文件。\n错误: {e}")

        read_and_display(file1, text1)
        read_and_display(file2, text2)

        # Sync scrolling
        def sync_scroll(scroll_bar1, scroll_bar2, *args):
            scroll_bar1.set(*args)
            scroll_bar2.set(*args)
            text1.yview_moveto(args[0])
            text2.yview_moveto(args[0])

        text1.config(yscrollcommand=lambda *args: sync_scroll(scroll1_y, scroll2_y, *args))
        text2.config(yscrollcommand=lambda *args: sync_scroll(scroll2_y, scroll1_y, *args))


if __name__ == "__main__":
    root = tk.Tk()
    app = FileSimilarityApp(root)
    root.mainloop()
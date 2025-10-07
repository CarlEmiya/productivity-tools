import os
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from difflib import SequenceMatcher
import threading
import time
import webbrowser


class FileSimilarityApp:
    def __init__(self, root):
        self.root = root
        self.root.title("文件名相似度比对工具")
        self.root.geometry("1000x700")

        # 存储选择的文件夹路径
        self.folders = []

        # 存储所有文件信息
        self.all_files = {}  # {folder_path: [file_names]}

        # 创建界面
        self.create_widgets()

    def create_widgets(self):
        # 顶部控制区域
        control_frame = tk.Frame(self.root)
        control_frame.pack(padx=10, pady=10, fill=tk.X)

        # 文件夹选择按钮
        tk.Button(control_frame, text="添加文件夹", command=self.add_folder).pack(side=tk.LEFT, padx=5)
        tk.Button(control_frame, text="移除选中文件夹", command=self.remove_folder).pack(side=tk.LEFT, padx=5)
        tk.Button(control_frame, text="清空所有文件夹", command=self.clear_folders).pack(side=tk.LEFT, padx=5)

        # 相似度阈值设置
        tk.Label(control_frame, text="相似度阈值 (%):").pack(side=tk.LEFT, padx=10)
        self.threshold = tk.Scale(control_frame, from_=0, to=100, orient=tk.HORIZONTAL, length=150)
        self.threshold.set(70)  # 默认阈值70%
        self.threshold.pack(side=tk.LEFT, padx=5)

        # 前缀处理选项
        self.remove_prefix_var = tk.BooleanVar(value=True)
        tk.Checkbutton(control_frame, text="移除相同前缀", variable=self.remove_prefix_var).pack(side=tk.LEFT, padx=10)

        # 排序选项
        self.sort_by_similarity_var = tk.BooleanVar(value=True)
        tk.Checkbutton(control_frame, text="按相似度排序", variable=self.sort_by_similarity_var).pack(side=tk.LEFT,
                                                                                                      padx=10)

        # 文件夹列表显示
        tk.Label(self.root, text="已选择的文件夹:").pack(anchor=tk.W, padx=10)
        self.folder_listbox = tk.Listbox(self.root, height=5)
        self.folder_listbox.pack(fill=tk.X, padx=10, pady=5)
        scroll = tk.Scrollbar(self.folder_listbox, command=self.folder_listbox.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.folder_listbox.config(yscrollcommand=scroll.set)

        # 状态显示
        self.status_var = tk.StringVar()
        self.status_var.set("准备就绪")
        tk.Label(self.root, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W).pack(side=tk.BOTTOM,
                                                                                                    fill=tk.X)

        # 处理按钮
        tk.Button(self.root, text="开始分析文件名相似度", command=self.start_analysis).pack(pady=10)

        # 结果显示区域
        tk.Label(self.root, text="相似文件结果:").pack(anchor=tk.W, padx=10)
        self.result_frame = tk.Frame(self.root)
        self.result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # 创建图标
        self.folder_icon = tk.PhotoImage(width=16, height=16)
        self.folder_icon.put("gray", to=(0, 0, 16, 16))  # 简单的灰色方块作为图标

        # 结果表格
        columns = ("图标1", "文件1", "图标2", "文件2", "相似度")
        self.tree = ttk.Treeview(self.result_frame, columns=columns, show="headings")

        # 设置列宽和标题
        self.tree.heading("图标1", text="")
        self.tree.heading("文件1", text="文件1")
        self.tree.heading("图标2", text="")
        self.tree.heading("文件2", text="文件2")
        self.tree.heading("相似度", text="相似度")

        self.tree.column("图标1", width=30, anchor=tk.CENTER)
        self.tree.column("文件1", width=350)
        self.tree.column("图标2", width=30, anchor=tk.CENTER)
        self.tree.column("文件2", width=350)
        self.tree.column("相似度", width=80, anchor=tk.CENTER)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 垂直滚动条
        scrollbar = ttk.Scrollbar(self.result_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 水平滚动条
        scrollbar_x = ttk.Scrollbar(self.result_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(xscroll=scrollbar_x.set)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)

        # 绑定双击事件，用于查看文件详细对比
        self.tree.bind("<Double-1>", self.on_double_click)

    def add_folder(self):
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.folders.append(folder_path)
            self.update_folder_list()
            self.status_var.set(f"已添加文件夹: {os.path.basename(folder_path)}")

    def remove_folder(self):
        selected_indices = self.folder_listbox.curselection()
        if not selected_indices:
            return

        # 从后往前删除，避免索引变化问题
        for i in sorted(selected_indices, reverse=True):
            del self.folders[i]

        self.update_folder_list()
        self.status_var.set("已移除选中文件夹")

    def clear_folders(self):
        if messagebox.askyesno("确认", "确定要清空所有已选择的文件夹吗?"):
            self.folders = []
            self.update_folder_list()
            self.status_var.set("已清空所有文件夹")

    def update_folder_list(self):
        self.folder_listbox.delete(0, tk.END)
        for folder in self.folders:
            self.folder_listbox.insert(tk.END, os.path.basename(folder))

    def start_analysis(self):
        if not self.folders:
            messagebox.showwarning("警告", "请先选择至少一个文件夹")
            return

        # 禁用按钮，防止重复点击
        self.status_var.set("正在收集文件信息...")
        self.root.config(cursor="wait")
        self.root.update()

        # 使用线程处理，避免界面卡顿
        threading.Thread(target=self.analyze_files, daemon=True).start()

    def analyze_files(self):
        try:
            # 收集所有文件
            self.all_files = {}
            total_files = 0

            for folder in self.folders:
                self.all_files[folder] = []
                for root, _, files in os.walk(folder):
                    for file in files:
                        self.all_files[folder].append(os.path.join(root, file))
                        total_files += 1

            if total_files == 0:
                messagebox.showinfo("结果", "未找到任何文件")
                self.root.config(cursor="")
                self.status_var.set("准备就绪")
                return

            self.status_var.set(f"已收集{total_files}个文件，正在分析相似度...")

            # 获取相似度阈值
            threshold = self.threshold.get() / 100.0

            # 清空之前的结果
            for item in self.tree.get_children():
                self.tree.delete(item)

            # 比较文件名相似度
            similar_files = []
            compared_pairs = set()  # 避免重复比较

            # 计算所有文件路径的共同前缀
            all_paths = []
            for folder in self.folders:
                all_paths.extend(self.all_files[folder])

            common_prefix = self.find_common_path_prefix(all_paths)

            # 遍历所有文件夹对
            folder_list = list(self.all_files.keys())
            for i in range(len(folder_list)):
                for j in range(i + 1, len(folder_list)):
                    folder1, folder2 = folder_list[i], folder_list[j]

                    # 遍历两个文件夹中的文件
                    for file1 in self.all_files[folder1]:
                        for file2 in self.all_files[folder2]:
                            # 生成唯一标识，避免重复比较
                            pair_id = tuple(sorted([file1, file2]))
                            if pair_id in compared_pairs:
                                continue
                            compared_pairs.add(pair_id)

                            # 计算相似度
                            base1 = os.path.basename(file1)
                            base2 = os.path.basename(file2)

                            # 移除相同前缀
                            if self.remove_prefix_var.get():
                                base1, base2 = self.remove_common_prefix(base1, base2)

                            similarity = SequenceMatcher(None, base1, base2).ratio()

                            # 如果相似度超过阈值，添加到结果
                            if similarity >= threshold:
                                # 移除共同路径前缀
                                display_file1 = file1[len(common_prefix):] if common_prefix else file1
                                display_file2 = file2[len(common_prefix):] if common_prefix else file2

                                # 如果路径以/开头，则移除
                                if display_file1.startswith(os.sep):
                                    display_file1 = display_file1[1:]
                                if display_file2.startswith(os.sep):
                                    display_file2 = display_file2[1:]

                                similar_files.append((file1, file2, similarity, display_file1, display_file2))

            # 按相似度排序
            if self.sort_by_similarity_var.get():
                similar_files.sort(key=lambda x: x[2], reverse=True)

            # 转换相似度为百分比字符串
            similar_files = [(f1, f2, f"{sim * 100:.1f}%", df1, df2) for f1, f2, sim, df1, df2 in similar_files]

            # 更新UI显示结果
            self.root.after(0, self.display_results, similar_files)

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("错误", f"分析过程中发生错误: {str(e)}"))
        finally:
            self.root.after(0, lambda: self.root.config(cursor=""))
            self.root.after(0, lambda: self.status_var.set(f"分析完成，找到{len(similar_files)}组相似文件"))

    def find_common_path_prefix(self, paths):
        """找到多个路径的共同前缀"""
        if not paths:
            return ""

        # 处理Windows和Unix路径分隔符
        sep = os.sep

        # 将路径分割为组件
        split_paths = [p.split(sep) for p in paths]

        # 找出最短路径的长度
        min_len = min(len(p) for p in split_paths)

        # 计算共同前缀
        common = []
        for i in range(min_len):
            components = [p[i] for p in split_paths]
            if all(c == components[0] for c in components):
                common.append(components[0])
            else:
                break

        # 重新组合共同前缀
        return sep.join(common) + sep if common else ""

    def remove_common_prefix(self, str1, str2):
        """移除两个字符串的共同前缀"""
        i = 0
        min_len = min(len(str1), len(str2))

        while i < min_len and str1[i] == str2[i]:
            i += 1

        # 确保我们不会移除整个字符串
        if i > 0 and (i < len(str1) or i < len(str2)):
            return str1[i:], str2[i:]
        return str1, str2

    def display_results(self, similar_files):
        for file1, file2, similarity, display1, display2 in similar_files:
            self.tree.insert("", tk.END, values=(self.folder_icon, display1, self.folder_icon, display2, similarity))

    def on_double_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        item = self.tree.identify_row(event.y)

        if not item:
            return

        if region.startswith("column"):
            col = int(self.tree.identify_column(event.x).replace('#', ''))
            values = self.tree.item(item, "values")

            # 检查是否点击了文件列
            if col in (2, 4):  # 第2列和第4列是文件路径
                # 获取原始文件路径（从all_files中查找）
                display_path = values[col - 1]

                # 找到完整路径
                full_path = None
                for folder in self.folders:
                    if display_path.startswith(os.path.basename(folder)) or os.path.basename(folder) in display_path:
                        # 构建可能的完整路径
                        possible_path = os.path.join(folder, display_path)
                        if os.path.exists(possible_path):
                            full_path = possible_path
                            break

                if full_path and os.path.exists(full_path):
                    # 打开文件所在的文件夹
                    folder = os.path.dirname(full_path)
                    os.startfile(folder) if os.name == 'nt' else webbrowser.open(f'file://{folder}')
                else:
                    messagebox.showwarning("警告", f"无法找到文件: {display_path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = FileSimilarityApp(root)
    root.mainloop()
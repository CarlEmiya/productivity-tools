import os
import sys
import time
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from pathlib import Path
from typing import Dict, List, Optional, Union
import threading


class FileSystemItem:
    """表示文件系统中的一个项目（文件或文件夹）"""

    def __init__(self, path: Path, is_directory: bool, size: int = 0):
        self.path = path  # 项目路径
        self.name = path.name  # 项目名称
        self.is_directory = is_directory  # 是否为目录
        self.size = size  # 大小（字节）
        self.children: List[FileSystemItem] = []  # 子项目列表

    def add_child(self, child: 'FileSystemItem') -> None:
        """添加子项目"""
        self.children.append(child)

    def get_total_size(self) -> int:
        """获取项目总大小（包括所有子项目）"""
        if not self.is_directory:
            return self.size
        return self.size + sum(child.get_total_size() for child in self.children)

    def to_dict(self) -> Dict:
        """转换为字典格式，便于序列化"""
        return {
            'path': str(self.path),
            'name': self.name,
            'is_directory': self.is_directory,
            'size': self.size,
            'children': [child.to_dict() for child in self.children]
        }


class DiskAnalyzer:
    """磁盘空间分析器"""

    def __init__(self, min_size_mb: float = 500.0, max_depth: int = -1, include_files: bool = False):
        self.min_size_mb = min_size_mb  # 最小显示大小（MB）
        self.max_depth = max_depth  # 最大扫描深度（-1表示不限制）
        self.include_files = include_files  # 是否包含文件
        self.total_files = 0  # 总文件数
        self.total_folders = 0  # 总文件夹数
        self.scan_time = 0.0  # 扫描时间（秒）
        self.progress_callback = None  # 进度回调函数
        self.status_callback = None  # 状态回调函数
        self.total_items = 0  # 总项目数（用于进度计算）
        self.processed_items = 0  # 已处理项目数

    def format_size(self, bytes_size: int) -> str:
        """格式化文件大小为人类可读的格式"""
        units = ['B', 'KB', 'MB', 'GB', 'TB']
        size = bytes_size
        unit_index = 0

        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1

        return f"{size:.2f} {units[unit_index]}"

    def estimate_total_items(self, path: Path, current_depth: int = 0) -> int:
        """估计总项目数（用于进度计算）"""
        if not path.exists():
            return 0

        if current_depth > self.max_depth >= 0:
            return 0

        try:
            if path.is_file():
                return 1 if self.include_files else 0

            count = 1  # 计算当前目录
            for item in path.iterdir():
                try:
                    count += self.estimate_total_items(item, current_depth + 1)
                except PermissionError:
                    pass
                except Exception:
                    pass

            return count
        except PermissionError:
            return 0
        except Exception:
            return 0

    def scan_directory(self, path: Path, current_depth: int = 0) -> Optional[FileSystemItem]:
        """递归扫描目录"""
        if not path.exists():
            return None

        if current_depth > self.max_depth >= 0:
            return None

        try:
            if path.is_file():
                if not self.include_files:
                    return None

                self.total_files += 1
                size = path.stat().st_size

                # 更新进度
                self.processed_items += 1
                if self.progress_callback:
                    progress = min(100, (self.processed_items / self.total_items) * 100)
                    self.progress_callback(progress)

                if self.status_callback:
                    self.status_callback(f"扫描文件: {path.name} ({self.format_size(size)})")

                return FileSystemItem(path, False, size)

            self.total_folders += 1
            directory = FileSystemItem(path, True)

            if self.status_callback:
                self.status_callback(f"扫描目录: {path.name}")

            # 扫描子项目
            children = []
            for item in path.iterdir():
                try:
                    child = self.scan_directory(item, current_depth + 1)
                    if child:
                        children.append(child)
                except PermissionError:
                    if self.status_callback:
                        self.status_callback(f"权限不足，跳过: {item.name}")
                    pass  # 忽略权限错误
                except Exception as e:
                    if self.status_callback:
                        self.status_callback(f"扫描出错，跳过 {item.name}: {str(e)}")
                    pass  # 忽略其他错误

            # 过滤小于最小大小的项目
            min_size_bytes = self.min_size_mb * 1024 * 1024
            filtered_children = []

            for child in children:
                total_size = child.get_total_size()
                if total_size >= min_size_bytes:
                    filtered_children.append(child)

            # 按大小排序（从大到小）
            filtered_children.sort(key=lambda x: x.get_total_size(), reverse=True)

            # 添加子项目并计算目录自身大小（元数据）
            directory.children = filtered_children
            directory.size = path.stat().st_size

            return directory

        except PermissionError:
            if self.status_callback:
                self.status_callback(f"权限不足，跳过目录: {path.name}")
            return None
        except Exception as e:
            if self.status_callback:
                self.status_callback(f"扫描目录出错: {path.name} - {str(e)}")
            return None

    def analyze(self, root_path: Union[str, Path]) -> Optional[FileSystemItem]:
        """分析指定路径的磁盘使用情况"""
        if isinstance(root_path, str):
            root_path = Path(root_path)

        # 估计总项目数
        if self.status_callback:
            self.status_callback(f"正在估算项目数量...")

        self.total_items = self.estimate_total_items(root_path)
        self.processed_items = 0

        if self.status_callback:
            self.status_callback(f"开始分析: {root_path}")
            self.status_callback(f"估计项目总数: {self.total_items}")

        start_time = time.time()
        root = self.scan_directory(root_path)
        self.scan_time = time.time() - start_time

        if self.status_callback:
            self.status_callback(f"分析完成，用时: {self.scan_time:.2f} 秒")

        # 确保进度条达到100%
        if self.progress_callback:
            self.progress_callback(100)

        return root

    def generate_nested_list(self, item: FileSystemItem, level: int = 0) -> str:
        """生成嵌套文字列表"""
        if not item:
            return ""

        indent = "  " * level
        size_str = self.format_size(item.get_total_size())

        if item.is_directory:
            line = f"{indent}- {item.name}/ ({size_str})\n"
        else:
            line = f"{indent}- {item.name} ({size_str})\n"

        for child in item.children:
            line += self.generate_nested_list(child, level + 1)

        return line

    def get_summary(self, root: FileSystemItem) -> str:
        """获取扫描摘要"""
        return (f"扫描路径: {root.path}\n"
                f"总大小: {self.format_size(root.get_total_size())}\n"
                f"文件夹数量: {self.total_folders}\n"
                f"文件数量: {self.total_files if self.include_files else 'N/A'}\n"
                f"扫描时间: {self.scan_time:.2f} 秒\n")


class DiskAnalyzerGUI:
    """磁盘空间分析器图形界面"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("磁盘空间分析工具")
        self.root.geometry("800x600")
        self.root.minsize(600, 500)

        # 设置中文字体支持
        self.root.option_add("*Font", "SimHei 10")

        # 创建分析器实例
        self.analyzer = DiskAnalyzer()
        self.scan_result = None
        self.analysis_in_progress = False

        # 创建界面元素
        self.create_widgets()

    def create_widgets(self):
        """创建界面组件"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 顶部设置区域
        settings_frame = ttk.LabelFrame(main_frame, text="分析设置", padding="10")
        settings_frame.pack(fill=tk.X, pady=(0, 10))

        # 路径选择
        path_frame = ttk.Frame(settings_frame)
        path_frame.pack(fill=tk.X, pady=5)

        ttk.Label(path_frame, text="分析路径:").pack(side=tk.LEFT, padx=(0, 10))

        self.path_var = tk.StringVar(value=str(Path.home()))
        path_entry = ttk.Entry(path_frame, textvariable=self.path_var, width=50)
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        browse_btn = ttk.Button(path_frame, text="浏览...", command=self.browse_directory)
        browse_btn.pack(side=tk.LEFT)

        # 选项设置
        options_frame = ttk.Frame(settings_frame)
        options_frame.pack(fill=tk.X, pady=5)

        ttk.Label(options_frame, text="最小显示大小 (MB):").pack(side=tk.LEFT, padx=(0, 10))

        self.min_size_var = tk.DoubleVar(value=500.0)  # 默认值改为500MB
        min_size_entry = ttk.Entry(options_frame, textvariable=self.min_size_var, width=10)
        min_size_entry.pack(side=tk.LEFT, padx=(0, 20))

        ttk.Label(options_frame, text="最大扫描深度:").pack(side=tk.LEFT, padx=(0, 10))

        self.depth_var = tk.StringVar(value="不限制")
        depth_combo = ttk.Combobox(options_frame, textvariable=self.depth_var,
                                   values=["不限制", "0", "1", "2", "3", "4", "5"],
                                   width=10, state="readonly")
        depth_combo.pack(side=tk.LEFT)
        depth_combo.current(0)

        # 添加是否扫描文件的复选框
        self.include_files_var = tk.BooleanVar(value=False)  # 默认不勾选
        include_files_checkbox = ttk.Checkbutton(
            options_frame,
            text="扫描文件",
            variable=self.include_files_var
        )
        include_files_checkbox.pack(side=tk.LEFT, padx=(20, 0))

        # 分析按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=5)

        self.analyze_btn = ttk.Button(button_frame, text="开始分析", command=self.start_analysis)
        self.analyze_btn.pack(side=tk.LEFT)

        self.copy_btn = ttk.Button(button_frame, text="复制结果", command=self.copy_result, state=tk.DISABLED)
        self.copy_btn.pack(side=tk.LEFT, padx=5)

        self.save_btn = ttk.Button(button_frame, text="保存结果", command=self.save_result, state=tk.DISABLED)
        self.save_btn.pack(side=tk.LEFT)

        # 进度条
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(5, 10))

        ttk.Label(progress_frame, text="进度:").pack(side=tk.LEFT, padx=(0, 10))

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, mode="determinate", length=300)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.progress_label = ttk.Label(progress_frame, text="0%", width=8)
        self.progress_label.pack(side=tk.LEFT, padx=10)

        # 分析状态
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(main_frame, textvariable=self.status_var, justify=tk.LEFT)
        status_label.pack(anchor=tk.W, pady=(0, 5))

        # 结果显示区域
        result_frame = ttk.LabelFrame(main_frame, text="分析结果", padding="10")
        result_frame.pack(fill=tk.BOTH, expand=True)

        # 摘要信息
        self.summary_var = tk.StringVar()
        summary_label = ttk.Label(result_frame, textvariable=self.summary_var, justify=tk.LEFT)
        summary_label.pack(anchor=tk.W, pady=(0, 5))

        # 结果文本框
        result_frame_inner = ttk.Frame(result_frame)
        result_frame_inner.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(result_frame_inner)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.result_text = tk.Text(result_frame_inner, wrap=tk.WORD, yscrollcommand=scrollbar.set)
        self.result_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.result_text.yview)

    def browse_directory(self):
        """浏览并选择目录"""
        directory = filedialog.askdirectory()
        if directory:
            self.path_var.set(directory)

    def update_progress(self, value):
        """更新进度条和进度标签"""
        self.progress_var.set(value)
        self.progress_label.config(text=f"{value:.1f}%")
        self.root.update_idletasks()

    def update_status(self, message):
        """更新状态信息并添加到结果文本框"""
        self.status_var.set(message)
        self.result_text.insert(tk.END, message + "\n")
        self.result_text.see(tk.END)  # 滚动到底部
        self.root.update_idletasks()

    def start_analysis(self):
        """开始分析磁盘空间"""
        if self.analysis_in_progress:
            return

        path = self.path_var.get()
        min_size = self.min_size_var.get()
        depth_str = self.depth_var.get()
        include_files = self.include_files_var.get()

        # 将"不限制"转换为-1，其他值转换为整数
        max_depth = -1 if depth_str == "不限制" else int(depth_str)

        if not path or not os.path.exists(path):
            messagebox.showerror("错误", "请输入有效的路径")
            return

        # 清空结果文本框
        self.result_text.delete(1.0, tk.END)

        # 更新分析器设置
        self.analyzer = DiskAnalyzer(min_size_mb=min_size, max_depth=max_depth, include_files=include_files)
        self.analyzer.progress_callback = self.update_progress
        self.analyzer.status_callback = self.update_status

        # 禁用分析按钮并显示进度条
        self.analyze_btn.config(state=tk.DISABLED)
        self.copy_btn.config(state=tk.DISABLED)
        self.save_btn.config(state=tk.DISABLED)
        self.progress_var.set(0)
        self.analysis_in_progress = True

        # 在新线程中执行分析，避免UI卡顿
        analysis_thread = threading.Thread(target=self.perform_analysis, args=(path,))
        analysis_thread.daemon = True
        analysis_thread.start()

    def perform_analysis(self, path):
        """执行磁盘分析"""
        try:
            # 执行分析
            self.scan_result = self.analyzer.analyze(path)

            if self.scan_result:
                # 生成摘要和结果
                summary = self.analyzer.get_summary(self.scan_result)
                result = self.analyzer.generate_nested_list(self.scan_result)

                # 清空结果文本框并显示最终结果
                self.root.after(0, self.clear_result_text)
                self.root.after(0, self.update_result_display, summary, result)
            else:
                self.root.after(0, messagebox.showerror, "错误", "分析失败，未获取到有效数据")

        except Exception as e:
            self.root.after(0, messagebox.showerror, "错误", f"分析过程中出错: {str(e)}")
        finally:
            # 恢复UI状态
            self.root.after(0, self.reset_ui_state)

    def clear_result_text(self):
        """清空结果文本框"""
        self.result_text.delete(1.0, tk.END)

    def update_result_display(self, summary, result):
        """更新结果显示"""
        self.summary_var.set(summary)
        self.result_text.insert(tk.END, result)
        self.copy_btn.config(state=tk.NORMAL)
        self.save_btn.config(state=tk.NORMAL)

    def reset_ui_state(self):
        """重置UI状态"""
        self.progress_var.set(100)
        self.progress_label.config(text="100.0%")
        self.analyze_btn.config(state=tk.NORMAL)
        self.analysis_in_progress = False

    def copy_result(self):
        """复制结果到剪贴板"""
        if self.scan_result:
            result = self.analyzer.get_summary(self.scan_result) + "\n"
            result += self.analyzer.generate_nested_list(self.scan_result)
            self.root.clipboard_clear()
            self.root.clipboard_append(result)
            messagebox.showinfo("提示", "结果已复制到剪贴板")

    def save_result(self):
        """保存结果到文件"""
        if not self.scan_result:
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            title="保存分析结果"
        )

        if file_path:
            try:
                result = self.analyzer.get_summary(self.scan_result) + "\n"
                result += self.analyzer.generate_nested_list(self.scan_result)

                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(result)

                messagebox.showinfo("提示", f"结果已保存到 {file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"保存文件时出错: {str(e)}")


def main():
    """主函数"""
    root = tk.Tk()
    app = DiskAnalyzerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
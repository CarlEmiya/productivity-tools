import os
import json
from datetime import datetime, timedelta

class SmartNumberEditor:
    def __init__(self):
        self.templates_dir = "./templates"
        self.timeline_dir = "./timeline"
        self.undo_stack = []
        self.redo_stack = []
        
        # 初始化目录
        os.makedirs(self.templates_dir, exist_ok=True)
        os.makedirs(self.timeline_dir, exist_ok=True)
        
        # 加载默认配置
        self.current_indent = "\t"  # 默认制表符缩进
        self.template_data = {
            "name": "默认模板",
            "previewPath": "",
            "levelSettings": {
                1: "1.",
                2: "1.1",
                3: "1.1.1"
            }
        }
        
    def save_template(self):
        """保存模板数据"""
        with open(os.path.join(self.templates_dir, "default.json"), 'w') as f:
            json.dump(self.template_data, f, ensure_ascii=False, indent=4)
            
    def take_snapshot(self, content):
        """创建时间线快照"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        snapshot_path = os.path.join(self.timeline_dir, f"snapshot_{timestamp}.json")
        
        snapshot = {
            "timestamp": timestamp,
            "content": content
        }
        
        with open(snapshot_path, 'w') as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=4)
            
    def undo(self):
        """撤回操作"""
        if self.undo_stack:
            last_state = self.undo_stack.pop()
            self.redo_stack.append(last_state)
            return last_state
        return None
        
    def redo(self):
        """重做操作"""
        if self.redo_stack:
            last_redo = self.redo_stack.pop()
            self.undo_stack.append(last_redo)
            return last_redo
        return None

if __name__ == "__main__":
    editor = SmartNumberEditor()
    from gui import run_gui
    from editor_core import EditorCore
    editor_core = EditorCore(editor)
    run_gui(editor_core)
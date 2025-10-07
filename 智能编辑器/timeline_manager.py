import os
import json
from datetime import datetime, timedelta

class TimelineManager:
    def __init__(self, timeline_dir, retention_days=10):
        self.timeline_dir = timeline_dir
        self.retention_days = retention_days
        os.makedirs(self.timeline_dir, exist_ok=True)
    
    def save_snapshot(self, content):
        """保存当前内容为时间线快照"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        snapshot_path = os.path.join(self.timeline_dir, f"snapshot_{timestamp}.json")
        
        snapshot = {
            "timestamp": timestamp,
            "description": f"编辑于 {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "content": content
        }
        
        with open(snapshot_path, 'w') as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=4)
        
        return snapshot_path
    
    def load_snapshot(self, snapshot_name):
        """加载指定时间线快照"""
        snapshot_path = os.path.join(self.timeline_dir, snapshot_name)
        if os.path.exists(snapshot_path):
            with open(snapshot_path, 'r') as f:
                return json.load(f)
        return None
    
    def list_snapshots(self):
        """列出所有时间线快照"""
        snapshots = []
        for file in sorted(os.listdir(self.timeline_dir), reverse=True):
            if file.startswith('snapshot_') and file.endswith('.json'):
                snapshots.append(file)
        return snapshots
    
    def cleanup_old_snapshots(self):
        """清理过期的快照"""
        now = datetime.now()
        for file in os.listdir(self.timeline_dir):
            if file.startswith('snapshot_') and file.endswith('.json'):
                file_path = os.path.join(self.timeline_dir, file)
                file_time = datetime.strptime(file[9:23], "%Y%m%d_%H%M%S")
                if (now - file_time) > timedelta(days=self.retention_days):
                    os.remove(file_path)
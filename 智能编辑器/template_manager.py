import os
import json
from PIL import Image

class TemplateManager:
    def __init__(self, templates_dir):
        self.templates_dir = templates_dir
        os.makedirs(self.templates_dir, exist_ok=True)
        
    def load_template(self, template_name):
        """加载模板数据"""
        template_path = os.path.join(self.templates_dir, f"{template_name}.json")
        if os.path.exists(template_path):
            with open(template_path, 'r') as f:
                return json.load(f)
        return None
    
    def save_template(self, template_data):
        """保存模板数据"""
        template_name = template_data.get('name', 'default')
        template_path = os.path.join(self.templates_dir, f"{template_name}.json")
        
        with open(template_path, 'w') as f:
            json.dump(template_data, f, ensure_ascii=False, indent=4)
        
    def save_preview_image(self, image_file, template_name):
        """保存模板预览图"""
        try:
            # 验证图片格式
            img = Image.open(image_file)
            preview_path = os.path.join(self.templates_dir, f"{template_name}_preview.png")
            img.save(preview_path)
            return preview_path
        except Exception as e:
            print(f"保存预览图失败: {e}")
            return None
    
    def list_templates(self):
        """列出所有可用模板"""
        templates = []
        for file in os.listdir(self.templates_dir):
            if file.endswith('.json'):
                template_name = file[:-5]  # 去掉.json后缀
                templates.append({
                    'name': template_name,
                    'preview': f"{template_name}_preview.png" if 
                              os.path.exists(os.path.join(self.templates_dir, f"{template_name}_preview.png")) 
                              else None
                })
        return templates
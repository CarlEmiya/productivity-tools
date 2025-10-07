import re

class EditorCore:
    def __init__(self, template_manager):
        self.template_manager = template_manager
        self.content = ""
        self.counters = {}
        
    def set_indent(self, indent_type, indent_size=4):
        """设置缩进类型和大小"""
        if indent_type == "tab":
            self.indent_char = "\t"
        else:
            self.indent_char = " " * indent_size
    
    def get_current_level(self, line):
        """获取当前行的层级"""
        if not line:
            return 1
            
        indent_count = 0
        for char in line:
            if char == self.indent_char:
                indent_count += 1
            else:
                break
                
        return indent_count + 1
    
    def generate_number(self, current_line):
        """根据当前行生成序号"""
        current_level = self.get_current_level(current_line)
        
        # 支持多种格式的序号
        level_formats = {
            1: ["一、", "1. "],
            2: ["{}. ", "({})", "a. "],
            3: ["（{}）", "{}. "],
            4: ["{}. "]
        }
        
        # 更新计数器
        if current_level not in self.counters:
            self.counters[current_level] = 1
        else:
            self.counters[current_level] += 1
            
        # 重置子层级计数器
        for level in list(self.counters.keys()):
            if level > current_level:
                self.counters[level] = 0
        
        # 生成序号
        counter = self.counters[current_level]
        if current_level == 1:
            # 一级序号支持中文和数字格式
            if counter <= 10:
                chinese_nums = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]
                return chinese_nums[counter-1] + "、"
            else:
                return str(counter) + ". "
        elif current_level in level_formats:
            formats = level_formats[current_level]
            format_index = (counter - 1) % len(formats)
            if "a. " in formats[format_index]:
                # 处理字母序号
                letter = chr(ord('a') + (counter - 1) % 26)
                return f"{letter}. "
            return formats[format_index].format(counter)
        else:
            return str(counter) + ". "
    
    def insert_new_line(self, current_line):
        """插入新行并生成序号"""
        indent = ""
        if current_line:
            # 获取当前缩进
            for char in current_line:
                if char == self.indent_char:
                    indent += char
                else:
                    break
                    
        number = self.generate_number(current_line)
        return f"{indent}{number} "
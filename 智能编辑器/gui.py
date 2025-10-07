from PyQt5.QtWidgets import QApplication, QMainWindow, QTextEdit, QVBoxLayout, QWidget, QPushButton
from PyQt5.QtCore import Qt
from editor_core import EditorCore

class MainWindow(QMainWindow):
    def __init__(self, editor_core):
        super().__init__()
        self.editor_core = editor_core
        self.setWindowTitle("智能序号编辑器")
        self.setGeometry(100, 100, 800, 600)
        
        # 主部件和布局
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout()
        self.central_widget.setLayout(self.layout)
        
        # 文本编辑区域
        self.text_edit = QTextEdit()
        self.layout.addWidget(self.text_edit)
        

        
    def add_new_line(self, cursor=None):
        """添加新行并自动生成序号"""
        if cursor is None:
            cursor = self.text_edit.textCursor()
        current_line = cursor.block().text()
        try:
            new_line = self.editor_core.insert_new_line(current_line)
            cursor.insertText("\n" + new_line)
        except Exception as e:
            print(f"Error inserting new line: {e}")
        
    def keyPressEvent(self, event):
        """重写按键事件，实现回车自动延续序号"""
        if event.key() == Qt.Key_Return:
            cursor = self.text_edit.textCursor()
            current_line = cursor.block().text()
            try:
                new_line = self.editor_core.insert_new_line(current_line)
                cursor.insertText("\n" + new_line)
                return
            except Exception as e:
                print(f"Error inserting new line: {e}")
                cursor.insertText("\n")
        super().keyPressEvent(event)

def run_gui(editor_core):
    app = QApplication([])
    window = MainWindow(editor_core)
    window.show()
    app.exec_()
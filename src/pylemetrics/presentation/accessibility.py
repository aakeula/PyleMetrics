"""Accessible native display settings; never alters Windows settings."""
from importlib.resources import files
from PySide6.QtGui import QColor,QPalette
from PySide6.QtWidgets import QApplication,QFormLayout,QLabel,QWidget

def contrast(enabled):
    app=QApplication.instance()
    if not hasattr(app,'normal_palette'):app.normal_palette=app.palette()
    palette=QPalette(app.normal_palette)
    if enabled:
        for role in (QPalette.ColorRole.Window,QPalette.ColorRole.Base,QPalette.ColorRole.Button,QPalette.ColorRole.AlternateBase):palette.setColor(role,QColor('black'))
        for role in (QPalette.ColorRole.WindowText,QPalette.ColorRole.Text,QPalette.ColorRole.ButtonText):palette.setColor(role,QColor('white'))
        palette.setColor(QPalette.ColorRole.Highlight,QColor('yellow'));palette.setColor(QPalette.ColorRole.HighlightedText,QColor('black'))
    app.setPalette(palette)
    app.setStyleSheet('''QWidget { font-size: 13px; }
        QLineEdit,QComboBox,QDateTimeEdit,QSpinBox,QPushButton,QTableView { border: 1px solid white; padding: 4px; }
        QGroupBox { border: 1px solid white; margin-top: 14px; }
        QGroupBox::title { subcontrol-origin: margin; }
        QWidget:focus { border: 2px solid yellow; }''' if enabled else files('pylemetrics.resources').joinpath('theme.qss').read_text())

def label_forms(root):
    """Expose visible form labels and buddies to Qt's native accessibility bridge."""
    for widget in [root,*root.findChildren(QWidget)]:
        layout=widget.layout()
        if not layout:continue
        layouts=[layout]
        while layouts:
            item_layout=layouts.pop()
            if isinstance(item_layout,QFormLayout):
                for row in range(item_layout.rowCount()):
                    label=item_layout.itemAt(row,QFormLayout.ItemRole.LabelRole)
                    field=item_layout.itemAt(row,QFormLayout.ItemRole.FieldRole)
                    if label and field and isinstance(label.widget(),QLabel) and field.widget():
                        control=field.widget();label.widget().setBuddy(control)
                        if not control.accessibleName():control.setAccessibleName(label.widget().text())
            for i in range(item_layout.count()):
                child=item_layout.itemAt(i).layout()
                if child:layouts.append(child)

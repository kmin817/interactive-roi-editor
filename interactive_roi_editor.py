import os
import sys
import json
from PySide6.QtCore import Qt, QPointF, QRectF, Signal, QObject
from PySide6.QtGui import QPen, QBrush, QColor, QPixmap, QImage, QPainter
from PySide6.QtWidgets import (QApplication, QMainWindow, QGraphicsView, QGraphicsScene, 
                               QGraphicsItem, QGraphicsEllipseItem, QGraphicsLineItem,
                               QListWidget, QVBoxLayout, QHBoxLayout, QWidget, QPushButton, 
                               QLabel, QSplitter, QMessageBox, QInputDialog, QGraphicsObject, QGraphicsTextItem)

IMAGE_PATH = 'config/songdoImages'
JSON_FILE_NAME = 'config/songdoJson/roi_config_final.json'

class HandleItem(QGraphicsEllipseItem):
    def __init__(self, pos, parent=None):
        r = 5
        super().__init__(-r, -r, r*2, r*2, parent)
        self.setPos(pos)
        self.setBrush(QBrush(QColor(255, 255, 255)))
        self.setPen(QPen(QColor(0, 0, 0), 2))
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemSendsGeometryChanges | QGraphicsItem.ItemIsSelectable)
        self.setCursor(Qt.SizeAllCursor)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged:
            if self.parentItem():
                self.parentItem().update_line_from_handles()
        return super().itemChange(change, value)

class DraggableLine(QGraphicsObject):
    def __init__(self, p1, p2, line_type='left', parent=None):
        super().__init__(parent)
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemSendsGeometryChanges)
        self.setCursor(Qt.SizeAllCursor)
        
        self.p1 = QPointF(*p1)
        self.p2 = QPointF(*p2)
        self.line_type = line_type
        
        self.handle1 = HandleItem(self.p1, self)
        self.handle2 = HandleItem(self.p2, self)
        self.update_color()

    def boundingRect(self):
        rect = QRectF(self.handle1.pos(), self.handle2.pos()).normalized()
        rect.adjust(-10, -10, 10, 10)
        return rect

    def update_color(self):
        if self.line_type == 'left':
            self.color = QColor(255, 0, 0) # Red
        else:
            self.color = QColor(0, 150, 255) # Blue

    def paint(self, painter, option, widget=None):
        pen = QPen(self.color, 3)
        if self.isSelected() or self.parentItem().isSelected():
            pen.setStyle(Qt.DashLine)
            pen.setWidth(5)
        painter.setPen(pen)
        painter.drawLine(self.handle1.pos(), self.handle2.pos())

    def update_line_from_handles(self):
        self.prepareGeometryChange()
        self.p1 = self.handle1.pos()
        self.p2 = self.handle2.pos()
        if self.parentItem():
            self.parentItem().update_connection()
        self.update()

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange:
            if self.parentItem():
                self.parentItem().update_connection()
        return super().itemChange(change, value)
        
    def get_coords(self):
        p1 = self.mapToScene(self.handle1.pos())
        p2 = self.mapToScene(self.handle2.pos())
        return [[int(p1.x()), int(p1.y())], [int(p2.x()), int(p2.y())]]


class DraggablePoint(QGraphicsEllipseItem):
    def __init__(self, pos, parent=None):
        r = 8
        super().__init__(-r, -r, r*2, r*2, parent)
        self.setPos(QPointF(*pos))
        self.setBrush(QBrush(QColor(0, 255, 0)))
        self.setPen(QPen(QColor(0, 0, 0), 2))
        # Removed ItemIsMovable since the point is locked to the line's midpoint
        self.setFlags(QGraphicsItem.ItemSendsGeometryChanges | QGraphicsItem.ItemIsSelectable)

    def paint(self, painter, option, widget=None):
        if self.isSelected() or (self.parentItem() and self.parentItem().isSelected()):
            self.setPen(QPen(QColor(255, 255, 0), 4))
        else:
            self.setPen(QPen(QColor(0, 0, 0), 2))
        super().paint(painter, option, widget)

    def get_coords(self):
        pos = self.scenePos()
        return [int(pos.x()), int(pos.y())]

class DraggableCircle(QGraphicsEllipseItem):
    def __init__(self, center, parent=None):
        r = 25  # Fixed radius for circle ROI
        super().__init__(-r, -r, r*2, r*2, parent)
        self.setPos(QPointF(*center))
        # Bright yellow with thick stroke
        self.setBrush(QBrush(QColor(255, 255, 0, 100))) 
        self.setPen(QPen(QColor(255, 255, 0), 4))
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemSendsGeometryChanges | QGraphicsItem.ItemIsSelectable)
        self.setCursor(Qt.SizeAllCursor)

    def paint(self, painter, option, widget=None):
        if self.isSelected() or (self.parentItem() and self.parentItem().isSelected()):
            self.setPen(QPen(QColor(255, 255, 255), 5))
        else:
            self.setPen(QPen(QColor(255, 255, 0), 4))
        super().paint(painter, option, widget)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange:
            if self.parentItem():
                self.parentItem().update_connection()
        return super().itemChange(change, value)
        
    def get_coords(self):
        pos = self.scenePos()
        return [int(pos.x()), int(pos.y())]

class ROIItem(QGraphicsObject):
    def __init__(self, lot_id, data):
        super().__init__()
        self.lot_id = lot_id
        self.setFlags(QGraphicsItem.ItemIsSelectable)
        
        point_data = data.get('point', [])
        roi_data = data.get('roi', [])
        
        if not point_data or not roi_data or not roi_data[0] or len(roi_data[0]) < 3:
            self.is_valid = False
            return
            
        self.is_valid = True
        
        line_info = roi_data[0]
        self.roi_type = line_info[0]
        
        if self.roi_type == "line" and len(line_info) >= 4:
            self.point_item = DraggablePoint(point_data, self)
            self.line_type = line_info[1]
            p1 = line_info[2]
            p2 = line_info[3]
            self.line_item = DraggableLine(p1, p2, self.line_type, self)
            self.circle_item = None
        elif self.roi_type == "circle":
            center = line_info[2]
            self.circle_item = DraggableCircle(center, self)
            self.point_item = None
            self.line_item = None
            self.line_type = None
        else:
            self.is_valid = False
            return
        
        self.conn_line = QGraphicsLineItem(self)
        self.conn_line.setPen(QPen(QColor(255, 200, 0, 180), 2, Qt.DashLine))
        self.conn_line.setZValue(-1)
        
        self.text_item = QGraphicsTextItem(self.lot_id[-4:], self)
        self.text_item.setDefaultTextColor(QColor(255, 255, 255))
        font = self.text_item.font()
        font.setPointSize(12)
        font.setBold(True)
        self.text_item.setFont(font)
        
        # Text background
        self.text_bg = QGraphicsRectItem(self)
        self.text_bg.setBrush(QBrush(QColor(0, 0, 0, 150)))
        self.text_bg.setPen(Qt.NoPen)
        self.text_bg.setZValue(1)
        self.text_item.setZValue(2)
        
        self.update_connection()

    def boundingRect(self):
        if not self.is_valid: return QRectF()
        return self.childrenBoundingRect()

    def paint(self, painter, option, widget=None):
        pass

    def update_connection(self):
        if self.roi_type == "line":
            l_p1 = self.line_item.pos() + self.line_item.handle1.pos()
            l_p2 = self.line_item.pos() + self.line_item.handle2.pos()
            
            center_x = (l_p1.x() + l_p2.x()) / 2.0
            center_y = (l_p1.y() + l_p2.y()) / 2.0
            
            # Automatically snap point_item to the midpoint of the line
            if self.point_item.pos() != QPointF(center_x, center_y):
                self.point_item.setPos(center_x, center_y)
                
            p_pt = self.point_item.pos()
            
            self.conn_line.setLine(p_pt.x(), p_pt.y(), center_x, center_y)
            self.conn_line.setVisible(True)
            
            self.text_item.setPos(p_pt.x() + 10, p_pt.y() - 30)
            self.text_bg.setRect(self.text_item.boundingRect().translated(self.text_item.pos()))
            
        elif self.roi_type == "circle":
            c_pt = self.circle_item.pos()
            self.conn_line.setVisible(False)
            
            self.text_item.setPos(c_pt.x() + 25, c_pt.y() - 25)
            self.text_bg.setRect(self.text_item.boundingRect().translated(self.text_item.pos()))
        
    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemSelectedHasChanged:
            # Check if C++ object still exists before updating
            try:
                if self.roi_type == "line":
                    self.point_item.update()
                    self.line_item.update()
                elif self.roi_type == "circle":
                    self.circle_item.update()
            except RuntimeError:
                pass
        return super().itemChange(change, value)

from PySide6.QtWidgets import QGraphicsRectItem

class ZoomableView(QGraphicsView):
    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.zoom_factor = 1.15

    def wheelEvent(self, event):
        if event.angleDelta().y() > 0:
            self.scale(self.zoom_factor, self.zoom_factor)
        else:
            self.scale(1 / self.zoom_factor, 1 / self.zoom_factor)


class InteractiveROIEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Interactive ROI Editor")
        self.resize(1400, 900)
        
        self.roi_data = {}
        self.current_cctv = None
        self.roi_items = {}  # lot_id -> ROIItem
        
        self.init_ui()
        self.load_data()

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout(main_widget)
        
        # Left Panel (Lists & Controls)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_panel.setFixedWidth(250)
        
        self.btn_save = QPushButton("데이터 저장 (Save)")
        self.btn_save.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 10px;")
        self.btn_save.clicked.connect(self.save_data)
        left_layout.addWidget(self.btn_save)
        
        self.btn_revert = QPushButton("되돌리기 (Ctrl+Z)\n[저장 전 상태로 복구]")
        self.btn_revert.setStyleSheet("background-color: #FF9800; color: white; font-weight: bold; padding: 8px;")
        self.btn_revert.clicked.connect(self.revert_changes)
        left_layout.addWidget(self.btn_revert)
        
        left_layout.addWidget(QLabel("CCTV 목록:"))
        self.cctv_list = QListWidget()
        self.cctv_list.currentItemChanged.connect(self.on_cctv_selected)
        left_layout.addWidget(self.cctv_list)
        
        left_layout.addWidget(QLabel("해당 CCTV의 ROI 목록:"))
        self.roi_list = QListWidget()
        self.roi_list.currentItemChanged.connect(self.on_roi_list_selected)
        left_layout.addWidget(self.roi_list)
        
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("추가 (+)")
        self.btn_add.clicked.connect(self.add_roi)
        self.btn_del = QPushButton("삭제 (-)")
        self.btn_del.clicked.connect(self.delete_roi)
        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_del)
        left_layout.addLayout(btn_layout)
        
        layout.addWidget(left_panel)
        
        # Right Panel (Graphics View)
        self.scene = QGraphicsScene()
        self.scene.selectionChanged.connect(self.on_scene_selection_changed)
        self.view = ZoomableView(self.scene)
        
        layout.addWidget(self.view, 1)

    def load_data(self):
        if os.path.exists(JSON_FILE_NAME):
            try:
                with open(JSON_FILE_NAME, 'r', encoding='utf-8') as f:
                    self.roi_data = json.load(f)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load JSON: {e}")
                self.roi_data = {}
        
        cctvs = []
        if os.path.exists(IMAGE_PATH):
            for file in sorted(os.listdir(IMAGE_PATH)):
                if file.lower().endswith(('.jpg', '.png', '.jpeg')):
                    cctvs.append(file.split('.')[0])
        
        self.cctv_list.clear()
        for c in cctvs:
            if c not in self.roi_data:
                self.roi_data[c] = {}
            self.cctv_list.addItem(c)
            
        if self.cctv_list.count() > 0:
            self.cctv_list.setCurrentRow(0)

    def on_cctv_selected(self, current, previous):
        if not current: return
        self.current_cctv = current.text()
        
        # Load Image
        img_path = os.path.join(IMAGE_PATH, f"{self.current_cctv}.jpg")
        self.scene.clear()
        self.roi_items.clear()
        self.roi_list.clear()
        
        if os.path.exists(img_path):
            pixmap = QPixmap(img_path)
            self.scene.addPixmap(pixmap)
            self.scene.setSceneRect(0, 0, pixmap.width(), pixmap.height())
        else:
            print(f"Image not found: {img_path}")
            
        # Load ROIs
        cctv_data = self.roi_data.get(self.current_cctv, {})
        for lot_id, data in cctv_data.items():
            self.roi_list.addItem(lot_id)
            item = ROIItem(lot_id, data)
            if item.is_valid:
                self.scene.addItem(item)
                self.roi_items[lot_id] = item

    def on_roi_list_selected(self, current, previous):
        if not current: return
        lot_id = current.text()
        item = self.roi_items.get(lot_id)
        if item:
            self.scene.clearSelection()
            item.setSelected(True)
            self.view.ensureVisible(item)

    def on_scene_selection_changed(self):
        try:
            if not self.scene: return
            selected = self.scene.selectedItems()
        except RuntimeError:
            return
            
        # Find the parent ROIItem if a child is selected
        roi_item = None
        for s in selected:
            if isinstance(s, ROIItem):
                roi_item = s
                break
            elif isinstance(s, (DraggableLine, DraggablePoint)):
                roi_item = s.parentItem()
                break
            elif isinstance(s, HandleItem):
                roi_item = s.parentItem().parentItem()
                break
                
        if roi_item:
            items = self.roi_list.findItems(roi_item.lot_id, Qt.MatchExactly)
            if items:
                self.roi_list.setCurrentItem(items[0])

    def save_data(self):
        if not self.current_cctv: return
        
        # Sync scene items back to roi_data
        cctv_data = self.roi_data.get(self.current_cctv, {})
        for lot_id, item in self.roi_items.items():
            if lot_id not in cctv_data:
                cctv_data[lot_id] = {}
                
            if item.roi_type == "line":
                point_coords = item.point_item.get_coords()
                roi_coords = item.line_item.get_coords()
                
                cctv_data[lot_id]['point'] = point_coords
                if 'roi' not in cctv_data[lot_id] or not cctv_data[lot_id]['roi'] or cctv_data[lot_id]['roi'][0][0] != "line":
                    cctv_data[lot_id]['roi'] = [["line", item.line_type, roi_coords[0], roi_coords[1]]]
                else:
                    cctv_data[lot_id]['roi'][0][2] = roi_coords[0]
                    cctv_data[lot_id]['roi'][0][3] = roi_coords[1]
                    
            elif item.roi_type == "circle":
                coords = item.circle_item.get_coords()
                cctv_data[lot_id]['point'] = coords
                cctv_data[lot_id]['roi'] = [["circle", None, coords, None]]
                
        try:
            with open(JSON_FILE_NAME, 'w', encoding='utf-8') as f:
                json.dump(self.roi_data, f, indent=3)
            QMessageBox.information(self, "저장 완료", "ROI 데이터가 성공적으로 저장되었습니다.")
        except Exception as e:
            QMessageBox.critical(self, "저장 실패", f"오류 발생: {str(e)}")

    def add_roi(self):
        if not self.current_cctv: return
        
        new_id, ok = QInputDialog.getText(self, "새로운 ROI 추가", "새로운 ROI의 고유 ID를 입력하세요:\n(예: PKS2509220000340)", text="PKS")
        if ok and new_id.strip():
            new_id = new_id.strip()
            if new_id in self.roi_items:
                QMessageBox.warning(self, "경고", "이미 존재하는 ID입니다.")
                return
                
            # Default placement in center of view
            center = self.view.mapToScene(self.view.viewport().rect().center())
            cx, cy = int(center.x()), int(center.y())
            
            data = {
                "point": [cx, cy + 50],
                "roi": [["line", "left", [cx - 100, cy], [cx + 100, cy]]]
            }
            
            self.roi_data[self.current_cctv][new_id] = data
            self.roi_list.addItem(new_id)
            item = ROIItem(new_id, data)
            self.scene.addItem(item)
            self.roi_items[new_id] = item
            
            self.scene.clearSelection()
            item.setSelected(True)

    def delete_roi(self):
        current = self.roi_list.currentItem()
        if not current: return
        lot_id = current.text()
        
        reply = QMessageBox.question(self, '삭제 확인', f"'{lot_id}' ROI를 삭제하시겠습니까?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            # Clear selection first to avoid triggering signals while item is not in scene
            self.scene.clearSelection()
            
            # Block signals while modifying the list to prevent premature selection changes
            self.roi_list.blockSignals(True)
            self.roi_list.takeItem(self.roi_list.row(current))
            self.roi_list.blockSignals(False)
            
            # Remove from scene
            item = self.roi_items.pop(lot_id, None)
            if item:
                self.scene.removeItem(item)
            
            # Remove from data
            if lot_id in self.roi_data.get(self.current_cctv, {}):
                del self.roi_data[self.current_cctv][lot_id]

    def revert_changes(self):
        if not self.current_cctv: return
        reply = QMessageBox.question(self, '되돌리기 확인', "저장하지 않은 모든 수정사항을 취소하고 원래 상태로 되돌리시겠습니까?", QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if reply == QMessageBox.Yes:
            # Simply reload the current CCTV
            self.on_cctv_selected(self.cctv_list.currentItem(), None)
            
    def keyPressEvent(self, event):
        if event.modifiers() & Qt.ControlModifier and event.key() == Qt.Key_Z:
            self.revert_changes()
        elif event.key() == Qt.Key_Delete or event.key() == Qt.Key_Backspace:
            self.delete_roi()
        elif event.modifiers() & Qt.ControlModifier and event.key() == Qt.Key_S:
            self.save_data()
        super().keyPressEvent(event)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InteractiveROIEditor()
    window.show()
    sys.exit(app.exec())

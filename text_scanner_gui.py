#!/usr/bin/env python3
"""
Printed Text Scanner GUI Application
A PyQt5-based OCR application with image loading, camera input, ROI selection, and text overlay.
"""

import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pytesseract
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QTextEdit, 
                             QFileDialog, QMessageBox, QGroupBox, QScrollArea)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal, QRect
from PyQt5.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QFont


class CameraThread(QThread):
    """Thread for capturing camera frames"""
    frame_ready = pyqtSignal(np.ndarray)
    
    def __init__(self):
        super().__init__()
        self.camera = None
        self.running = False
        
    def start_camera(self):
        """Initialize and start camera"""
        self.camera = cv2.VideoCapture(0)
        if not self.camera.isOpened():
            return False
        self.running = True
        self.start()
        return True
        
    def stop_camera(self):
        """Stop camera and thread"""
        self.running = False
        if self.camera:
            self.camera.release()
        self.wait()
        
    def run(self):
        """Capture frames continuously"""
        while self.running:
            ret, frame = self.camera.read()
            if ret:
                # Convert BGR to RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                self.frame_ready.emit(frame_rgb)
            self.msleep(30)  # ~30 FPS


class OCRProcessor:
    """Handles OCR processing with PyTesseract"""
    
    @staticmethod
    def process_image(image, roi=None):
        """
        Process image with OCR
        
        Args:
            image: PIL Image or numpy array
            roi: Tuple (x, y, width, height) for region of interest, or None for full image
            
        Returns:
            Tuple (text, boxes) where boxes contains bounding box information
        """
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)
        
        # Crop to ROI if specified
        if roi:
            x, y, w, h = roi
            image = image.crop((x, y, x + w, y + h))
        
        # Perform OCR with bounding boxes
        try:
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            text = pytesseract.image_to_string(image)
            
            # Extract bounding boxes
            boxes = []
            n_boxes = len(data['text'])
            for i in range(n_boxes):
                if int(data['conf'][i]) > 0:  # Confidence > 0
                    x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
                    word_text = data['text'][i].strip()
                    if word_text:
                        boxes.append({
                            'text': word_text,
                            'bbox': (x, y, w, h),
                            'conf': int(data['conf'][i])
                        })
            
            return text.strip(), boxes
        except Exception as e:
            return f"OCR Error: {str(e)}", []


class ImageLabel(QLabel):
    """Custom QLabel for image display with ROI selection"""
    
    roi_selected = pyqtSignal(QRect)
    
    def __init__(self):
        super().__init__()
        self.setMinimumSize(640, 480)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("border: 2px solid gray;")
        self.setScaledContents(False)
        
        self.roi_start = None
        self.roi_end = None
        self.roi_rect = None
        self.selecting_roi = False
        
    def mousePressEvent(self, event):
        """Start ROI selection"""
        if event.button() == Qt.LeftButton:
            self.selecting_roi = True
            self.roi_start = event.pos()
            self.roi_end = event.pos()
            
    def mouseMoveEvent(self, event):
        """Update ROI selection"""
        if self.selecting_roi:
            self.roi_end = event.pos()
            self.update()
            
    def mouseReleaseEvent(self, event):
        """Complete ROI selection"""
        if event.button() == Qt.LeftButton and self.selecting_roi:
            self.selecting_roi = False
            if self.roi_start and self.roi_end:
                # Calculate ROI rectangle
                x1 = min(self.roi_start.x(), self.roi_end.x())
                y1 = min(self.roi_start.y(), self.roi_end.y())
                x2 = max(self.roi_start.x(), self.roi_end.x())
                y2 = max(self.roi_start.y(), self.roi_end.y())
                
                # Adjust for image scaling
                pixmap = self.pixmap()
                if pixmap:
                    label_size = self.size()
                    pixmap_size = pixmap.size()
                    
                    # Calculate scale factor
                    scale_x = pixmap_size.width() / label_size.width()
                    scale_y = pixmap_size.height() / label_size.height()
                    
                    # Get actual image coordinates
                    img_x1 = int(x1 * scale_x)
                    img_y1 = int(y1 * scale_y)
                    img_x2 = int(x2 * scale_x)
                    img_y2 = int(y2 * scale_y)
                    
                    self.roi_rect = QRect(img_x1, img_y1, img_x2 - img_x1, img_y2 - img_y1)
                    self.roi_selected.emit(self.roi_rect)
            self.update()
            
    def paintEvent(self, event):
        """Draw ROI selection rectangle"""
        super().paintEvent(event)
        if self.selecting_roi and self.roi_start and self.roi_end:
            painter = QPainter(self)
            pen = QPen(QColor(255, 0, 0), 2, Qt.DashLine)
            painter.setPen(pen)
            
            x1 = min(self.roi_start.x(), self.roi_end.x())
            y1 = min(self.roi_start.y(), self.roi_end.y())
            x2 = max(self.roi_start.x(), self.roi_end.x())
            y2 = max(self.roi_start.y(), self.roi_end.y())
            
            painter.drawRect(x1, y1, x2 - x1, y2 - y1)
            
    def clear_roi(self):
        """Clear ROI selection"""
        self.roi_rect = None
        self.roi_start = None
        self.roi_end = None
        self.update()


class TextScannerGUI(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.current_image = None
        self.current_image_array = None
        self.roi = None
        self.camera_thread = None
        self.ocr_boxes = []
        
        self.init_ui()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Printed Text Scanner - OCR Application")
        self.setGeometry(100, 100, 1200, 800)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Left panel - Image display
        left_panel = QVBoxLayout()
        
        # Image display group
        image_group = QGroupBox("Image Preview")
        image_layout = QVBoxLayout()
        
        self.image_label = ImageLabel()
        self.image_label.roi_selected.connect(self.on_roi_selected)
        image_layout.addWidget(self.image_label)
        
        # Image controls
        image_controls = QHBoxLayout()
        
        self.load_btn = QPushButton("Load Image")
        self.load_btn.clicked.connect(self.load_image)
        image_controls.addWidget(self.load_btn)
        
        self.camera_btn = QPushButton("Start Camera")
        self.camera_btn.clicked.connect(self.toggle_camera)
        image_controls.addWidget(self.camera_btn)
        
        self.capture_btn = QPushButton("Capture Frame")
        self.capture_btn.clicked.connect(self.capture_frame)
        self.capture_btn.setEnabled(False)
        image_controls.addWidget(self.capture_btn)
        
        self.clear_roi_btn = QPushButton("Clear ROI")
        self.clear_roi_btn.clicked.connect(self.clear_roi)
        image_controls.addWidget(self.clear_roi_btn)
        
        image_layout.addLayout(image_controls)
        image_group.setLayout(image_layout)
        left_panel.addWidget(image_group)
        
        # OCR button
        self.ocr_btn = QPushButton("Run OCR")
        self.ocr_btn.setStyleSheet("font-size: 14px; font-weight: bold; padding: 10px;")
        self.ocr_btn.clicked.connect(self.run_ocr)
        left_panel.addWidget(self.ocr_btn)
        
        main_layout.addLayout(left_panel, 2)
        
        # Right panel - Text display
        right_panel = QVBoxLayout()
        
        # Extracted text group
        text_group = QGroupBox("Extracted Text")
        text_layout = QVBoxLayout()
        
        self.text_display = QTextEdit()
        self.text_display.setReadOnly(True)
        self.text_display.setMinimumWidth(300)
        text_layout.addWidget(self.text_display)
        
        text_group.setLayout(text_layout)
        right_panel.addWidget(text_group)
        
        # Options group
        options_group = QGroupBox("Options")
        options_layout = QVBoxLayout()
        
        self.overlay_checkbox = QPushButton("Toggle Overlay")
        self.overlay_checkbox.setCheckable(True)
        self.overlay_checkbox.setChecked(True)
        self.overlay_checkbox.clicked.connect(self.toggle_overlay)
        options_layout.addWidget(self.overlay_checkbox)
        
        options_group.setLayout(options_layout)
        right_panel.addWidget(options_group)
        
        right_panel.addStretch()
        main_layout.addLayout(right_panel, 1)
        
    def load_image(self):
        """Load image from file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Image", "", 
            "Image Files (*.png *.jpg *.jpeg *.bmp *.tiff *.gif)"
        )
        
        if file_path:
            try:
                # Load image
                image = Image.open(file_path)
                self.current_image = image
                self.current_image_array = np.array(image)
                
                # Display image
                self.display_image(image)
                self.clear_roi()
                self.text_display.clear()
                self.ocr_boxes = []
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load image: {str(e)}")
                
    def display_image(self, image, overlay=True):
        """Display image in the label"""
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)
        
        # Create overlay if OCR boxes exist
        if overlay and self.ocr_boxes and self.overlay_checkbox.isChecked():
            image = self.create_overlay(image.copy())
        
        # Convert PIL Image to QPixmap
        if image.mode == 'RGB':
            rgb_image = image
        else:
            rgb_image = image.convert('RGB')
        
        h, w = rgb_image.size
        bytes_per_line = 3 * w
        q_image = QImage(rgb_image.tobytes(), w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(q_image)
        
        # Scale to fit label while maintaining aspect ratio
        label_size = self.image_label.size()
        scaled_pixmap = pixmap.scaled(
            label_size, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.image_label.setPixmap(scaled_pixmap)
        
    def create_overlay(self, image):
        """Create overlay showing detected text boxes"""
        if not self.ocr_boxes:
            return image
            
        draw = ImageDraw.Draw(image)
        
        # Try to load a font, fallback to default if not available
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
        except:
            try:
                font = ImageFont.truetype("arial.ttf", 12)
            except:
                font = ImageFont.load_default()
        
        for box in self.ocr_boxes:
            x, y, w, h = box['bbox']
            text = box['text']
            conf = box['conf']
            
            # Draw rectangle
            draw.rectangle([x, y, x + w, y + h], outline="red", width=2)
            
            # Draw text label
            if text:
                # Background for text
                bbox = draw.textbbox((x, y - 15), text, font=font)
                draw.rectangle(bbox, fill="red")
                draw.text((x, y - 15), text, fill="white", font=font)
        
        return image
        
    def toggle_camera(self):
        """Toggle camera on/off"""
        if self.camera_thread and self.camera_thread.running:
            # Stop camera
            self.camera_thread.stop_camera()
            self.camera_thread = None
            self.camera_btn.setText("Start Camera")
            self.capture_btn.setEnabled(False)
        else:
            # Start camera
            self.camera_thread = CameraThread()
            self.camera_thread.frame_ready.connect(self.on_camera_frame)
            if self.camera_thread.start_camera():
                self.camera_btn.setText("Stop Camera")
                self.capture_btn.setEnabled(True)
            else:
                QMessageBox.warning(self, "Error", "Failed to open camera")
                self.camera_thread = None
                
    def on_camera_frame(self, frame):
        """Handle camera frame"""
        self.current_image_array = frame
        self.current_image = Image.fromarray(frame)
        self.display_image(frame, overlay=False)
        
    def capture_frame(self):
        """Capture current camera frame"""
        if self.current_image_array is not None:
            self.display_image(self.current_image_array, overlay=True)
            self.clear_roi()
            self.text_display.clear()
            self.ocr_boxes = []
            
    def on_roi_selected(self, rect):
        """Handle ROI selection"""
        if self.current_image_array is not None:
            # Convert QRect to tuple
            self.roi = (rect.x(), rect.y(), rect.width(), rect.height())
            
    def clear_roi(self):
        """Clear ROI selection"""
        self.roi = None
        self.image_label.clear_roi()
        
    def toggle_overlay(self):
        """Toggle text overlay display"""
        if self.current_image is not None:
            self.display_image(self.current_image, overlay=True)
            
    def run_ocr(self):
        """Run OCR on current image"""
        if self.current_image is None:
            QMessageBox.warning(self, "Warning", "Please load or capture an image first")
            return
            
        # Disable button during processing
        self.ocr_btn.setEnabled(False)
        self.ocr_btn.setText("Processing...")
        QApplication.processEvents()
        
        try:
            # Process OCR
            text, boxes = OCRProcessor.process_image(self.current_image, self.roi)
            
            # Store boxes for overlay
            self.ocr_boxes = boxes
            
            # Display text
            self.text_display.setPlainText(text)
            
            # Update image with overlay
            if self.current_image:
                self.display_image(self.current_image, overlay=True)
                
            # Show result message
            word_count = len([b for b in boxes if b['text']])
            QMessageBox.information(
                self, "OCR Complete", 
                f"Extracted {word_count} words from the image."
            )
            
        except Exception as e:
            QMessageBox.critical(self, "OCR Error", f"Failed to process image: {str(e)}")
        finally:
            self.ocr_btn.setEnabled(True)
            self.ocr_btn.setText("Run OCR")


def main():
    """Main entry point"""
    # Check if Tesseract is installed
    try:
        pytesseract.get_tesseract_version()
    except Exception:
        print("Error: Tesseract OCR is not installed or not in PATH")
        print("Please install Tesseract OCR:")
        print("  - Ubuntu/Debian: sudo apt-get install tesseract-ocr")
        print("  - macOS: brew install tesseract")
        print("  - Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki")
        sys.exit(1)
    
    app = QApplication(sys.argv)
    window = TextScannerGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()


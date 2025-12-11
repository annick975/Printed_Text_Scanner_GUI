# Printed Text Scanner GUI Application

A comprehensive PyQt5-based OCR (Optical Character Recognition) application that allows you to extract text from images using PyTesseract. This application includes image loading, live camera input, ROI (Region of Interest) selection, and text overlay visualization.

## Features

✅ **Image Loading**: Load images from your file system (PNG, JPG, JPEG, BMP, TIFF, GIF)  
✅ **Live Camera Input**: Real-time camera feed for capturing images  
✅ **ROI Selection**: Select a specific region of interest for OCR processing  
✅ **OCR Processing**: Extract text using PyTesseract  
✅ **Text Display**: View extracted text in a dedicated text area  
✅ **Overlay Preview**: Visualize detected text with bounding boxes overlaid on the image  
✅ **Toggle Overlay**: Enable/disable text overlay display  

## Requirements

### System Dependencies

**Tesseract OCR** must be installed on your system:

- **Ubuntu/Debian**: 
  ```bash
  sudo apt-get update
  sudo apt-get install tesseract-ocr
  ```

- **macOS**: 
  ```bash
  brew install tesseract
  ```

- **Windows**: 
  Download and install from [UB Mannheim Tesseract](https://github.com/UB-Mannheim/tesseract/wiki)

### Python Dependencies

Install Python packages using pip:

```bash
pip install -r requirements.txt
```

Or install individually:

```bash
pip install PyQt5==5.15.10 pytesseract==0.3.10 Pillow==10.1.0 opencv-python==4.8.1.78 numpy==1.24.3
```

## Installation

1. Clone or download this repository
2. Navigate to the project directory:
   ```bash
   cd text_scanner_app
   ```
3. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Ensure Tesseract OCR is installed and accessible in your PATH

## Usage

### Running the Application

```bash
python text_scanner_gui.py
```

### How to Use

1. **Load an Image**:
   - Click the "Load Image" button
   - Select an image file from your file system
   - The image will be displayed in the preview area

2. **Use Live Camera**:
   - Click "Start Camera" to begin live camera feed
   - Position your document/text in front of the camera
   - Click "Capture Frame" to capture the current frame
   - Click "Stop Camera" when done

3. **Select ROI (Region of Interest)**:
   - After loading or capturing an image, click and drag on the image to select a region
   - A red dashed rectangle will show your selection
   - Only the selected region will be processed by OCR
   - Click "Clear ROI" to remove the selection and process the entire image

4. **Run OCR**:
   - Click the "Run OCR" button
   - The application will process the image (or selected ROI)
   - Extracted text will appear in the "Extracted Text" panel
   - Detected words will be overlaid on the image with red bounding boxes

5. **Toggle Overlay**:
   - Use the "Toggle Overlay" button to show/hide text bounding boxes on the image
   - When enabled, detected text is displayed with red rectangles and labels

## Application Layout

- **Left Panel**: 
  - Image preview area with ROI selection
  - Control buttons (Load Image, Camera, Capture, Clear ROI)
  - Run OCR button

- **Right Panel**:
  - Extracted text display area
  - Options (Toggle Overlay)

## Technical Details

### Architecture

- **GUI Framework**: PyQt5
- **OCR Engine**: PyTesseract (Tesseract OCR)
- **Image Processing**: PIL/Pillow, OpenCV
- **Camera Handling**: OpenCV VideoCapture with QThread for non-blocking operation

### Key Components

- `CameraThread`: QThread subclass for capturing camera frames without blocking the GUI
- `OCRProcessor`: Static class for processing images with PyTesseract
- `ImageLabel`: Custom QLabel with ROI selection capabilities
- `TextScannerGUI`: Main application window and controller

## Troubleshooting

### Camera Not Working

- Ensure your camera is connected and not being used by another application
- On Linux, you may need to grant camera permissions
- Try changing the camera index in `CameraThread.start_camera()` (change `0` to `1` or `2`)

### Tesseract Not Found

- Verify Tesseract is installed: `tesseract --version`
- On Windows, you may need to set the Tesseract path:
  ```python
  pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
  ```

### Poor OCR Results

- Ensure good image quality (high resolution, good contrast)
- Use ROI selection to focus on specific text regions
- Ensure text is clearly visible and not blurred
- Try preprocessing the image (adjust brightness/contrast) before loading

## License

This project is created for educational purposes as part of Week 13 - Assignment 2.

## Author

Created for AI Without ML course assignment.


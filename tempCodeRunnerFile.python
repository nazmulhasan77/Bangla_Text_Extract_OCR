import easyocr
import pyperclip
import keyboard
import mss
import numpy as np
import cv2
from PIL import Image, ImageEnhance, ImageFilter
import tkinter as tk

print("🚀 Bangla OCR Grabber (Improved Version) Started")
print("Hotkey: Win + Shift + B")
print("Press Esc to exit.\n")

# Load EasyOCR
reader = easyocr.Reader(['bn', 'en'], gpu=False)

def preprocess_image(img_array):
    """Advanced preprocessing specifically for Bangla OCR"""
    # Convert to numpy array if needed
    if isinstance(img_array, Image.Image):
        img = np.array(img_array)
    else:
        img = img_array

    # Convert to grayscale
    if len(img.shape) == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    else:
        gray = img

    # Resize to improve small text detection (important for Bangla)
    height, width = gray.shape
    scale = 2.0 if max(height, width) < 800 else 1.5
    gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    # Denoise
    gray = cv2.fastNlMeansDenoising(gray, None, h=10, searchWindowSize=21, templateWindowSize=7)

    # Increase contrast using CLAHE (very good for Bangla)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
    gray = clahe.apply(gray)

    # Adaptive thresholding (best for varying lighting)
    binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                   cv2.THRESH_BINARY, 11, 2)

    # Optional: Light morphological operations to clean text
    kernel = np.ones((2,2), np.uint8)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

    return binary

class RegionSelector:
    def __init__(self):
        self.root = tk.Tk()
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-alpha", 0.25)
        self.root.attributes("-topmost", True)
        self.root.config(bg='black')
        
        self.canvas = tk.Canvas(self.root, cursor="cross", bg='black', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        self.start_x = None
        self.start_y = None
        self.rect = None
        
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.root.bind("<Escape>", lambda e: self.root.destroy())
    
    def on_press(self, event):
        self.start_x = event.x
        self.start_y = event.y
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y, 
                                                 outline='lime', width=3)
    
    def on_drag(self, event):
        self.canvas.coords(self.rect, self.start_x, self.start_y, event.x, event.y)
    
    def on_release(self, event):
        x1 = min(self.start_x, event.x)
        y1 = min(self.start_y, event.y)
        x2 = max(self.start_x, event.x)
        y2 = max(self.start_y, event.y)
        
        if x2 - x1 < 60 or y2 - y1 < 30:
            self.root.destroy()
            return
        
        with mss.mss() as sct:
            monitor = {"top": y1, "left": x1, "width": x2-x1, "height": y2-y1}
            screenshot = sct.grab(monitor)
            img = np.array(screenshot)
        
        # Advanced preprocessing
        processed = preprocess_image(img)
        
        # Better EasyOCR settings for Bangla
        result = reader.readtext(
            processed, 
            detail=0, 
            paragraph=True,
            width_ths=0.8,
            height_ths=0.7,
            text_threshold=0.6,
            low_text=0.3
        )
        
        text = "\n\n".join(result).strip()
        
        if text:
            pyperclip.copy(text)
            print(f"✅ Text copied! ({len(text)} characters)")
            print("-" * 60)
            print(text)
            print("-" * 60)
        else:
            print("⚠️  No text detected. Try selecting clearer text.")
        
        self.root.destroy()


def start_grab():
    print("🖱️  Click + Drag to select region...")
    selector = RegionSelector()
    selector.root.mainloop()


keyboard.add_hotkey('win+shift+b', start_grab)

print("✅ Ready! Press Win + Shift + B\n")

try:
    keyboard.wait('esc')
except KeyboardInterrupt:
    print("\nExiting...")
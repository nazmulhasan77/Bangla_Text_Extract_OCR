import easyocr
import pyperclip
import keyboard
import mss
import numpy as np
import cv2
import tkinter as tk

print("🚀 Bangla OCR Grabber - Coordinate Fixed Version")
print("Hotkeys:")
print("   Win + Shift + B  →  Select Region with Mouse")
print("   Win + Shift + F  →  Capture Full Screen")
print("   Esc              →  Exit Program\n")

# Load EasyOCR
reader = easyocr.Reader(['bn', 'en'], gpu=False)

def preprocess_image(img_array):
    """Advanced preprocessing for better Bangla accuracy"""
    if len(img_array.shape) == 3:
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = img_array

    # Resize for small Bangla text
    h, w = gray.shape
    scale = 2.0 if max(h, w) < 1000 else 1.6
    gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    # Denoise + Contrast
    gray = cv2.fastNlMeansDenoising(gray, None, h=9, searchWindowSize=21, templateWindowSize=7)
    clahe = cv2.createCLAHE(clipLimit=3.5, tileGridSize=(8, 8))
    gray = clahe.apply(gray)

    # Thresholding
    binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY_INV, 11, 2)

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

    return binary


def run_ocr(img):
    processed = preprocess_image(img)
    result = reader.readtext(
        processed,
        detail=0,
        paragraph=True,
        width_ths=0.75,
        height_ths=0.65,
        text_threshold=0.55,
        low_text=0.3,
        rotation_info=[0, 90, 180, 270]
    )
    return "\n\n".join(result).strip()


class RegionSelector:
    def __init__(self):
        self.root = tk.Tk()
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-alpha", 0.20)
        self.root.attributes("-topmost", True)
        self.root.config(bg='black')
        
        self.canvas = tk.Canvas(self.root, cursor="cross", bg='black', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        self.start_x = self.start_y = 0
        self.rect = None
        
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.root.bind("<Escape>", lambda e: self.root.destroy())
    
    def on_press(self, event):
        self.start_x = event.x_root
        self.start_y = event.y_root
        if self.rect:
            self.canvas.delete(self.rect)
        # Draw rectangle relative to canvas
        self.rect = self.canvas.create_rectangle(event.x, event.y, event.x, event.y,
                                                 outline='#00ff00', width=3)
    
    def on_drag(self, event):
        if self.rect:
            self.canvas.coords(self.rect, 
                               self.start_x - self.root.winfo_rootx(),
                               self.start_y - self.root.winfo_rooty(),
                               event.x, event.y)
    
    def on_release(self, event):
        # Use absolute screen coordinates for capture
        left   = min(self.start_x, event.x_root)
        top    = min(self.start_y, event.y_root)
        right  = max(self.start_x, event.x_root)
        bottom = max(self.start_y, event.y_root)
        
        width = right - left
        height = bottom - top
        
        if width < 80 or height < 40:
            self.root.destroy()
            return
        
        # Capture exact selected area using absolute coords
        with mss.mss() as sct:
            monitor = {"left": left, "top": top, "width": width, "height": height}
            screenshot = sct.grab(monitor)
            img = np.array(screenshot)
        
        text = run_ocr(img)
        
        if text:
            pyperclip.copy(text)
            print(f"✅ Region Captured & Copied! ({len(text)} characters)")
            print("-" * 70)
            print(text)
            print("-" * 70)
        else:
            print("⚠️  No text detected in the selected area.")
        
        self.root.destroy()


def capture_full_screen():
    print("📸 Capturing Full Screen...")
    with mss.mss() as sct:
        monitor = sct.monitors[0]   # Primary monitor
        screenshot = sct.grab(monitor)
        img = np.array(screenshot)
    
    text = run_ocr(img)
    
    if text:
        pyperclip.copy(text)
        print(f"✅ Full Screen Captured & Copied! ({len(text)} characters)")
        print("-" * 70)
        print(text)
        print("-" * 70)
    else:
        print("⚠️  No text detected on full screen.")


def start_region_grab():
    print("🖱️  Click + Drag to select the desired area...")
    selector = RegionSelector()
    selector.root.mainloop()


# Register Hotkeys
keyboard.add_hotkey('win+shift+b', start_region_grab)
keyboard.add_hotkey('win+shift+f', capture_full_screen)

print("✅ Ready!")
print("Press Win + Shift + B for region selection")
print("Press Win + Shift + F for full screen\n")

try:
    keyboard.wait('esc')
except KeyboardInterrupt:
    print("\nExiting...")
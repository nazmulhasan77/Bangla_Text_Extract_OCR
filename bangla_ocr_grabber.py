import easyocr
import pyperclip
import keyboard
import mss
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import tkinter as tk

print("🚀 Bangla OCR Grabber (with Region Select) Started")
print("Hotkey: Win + Shift + B")
print("Press Esc to exit the program.\n")

# Load EasyOCR reader (first time it will download models - takes time)
reader = easyocr.Reader(['bn', 'en'], gpu=False)

def preprocess_image(img_array):
    """Improve image quality for better Bangla OCR accuracy"""
    pil_img = Image.fromarray(img_array)
    pil_img = pil_img.convert('L')                    # Convert to Grayscale
    pil_img = ImageEnhance.Contrast(pil_img).enhance(2.2)   # Increase contrast
    pil_img = ImageEnhance.Sharpness(pil_img).enhance(1.8)  # Increase sharpness
    pil_img = pil_img.filter(ImageFilter.MedianFilter())    # Reduce noise
    return np.array(pil_img)


class RegionSelector:
    """Transparent fullscreen window to select region with mouse"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.attributes("-fullscreen", True)      # Full screen overlay
        self.root.attributes("-alpha", 0.3)            # Make it semi-transparent
        self.root.attributes("-topmost", True)         # Keep on top
        self.root.config(bg='black')
        
        self.canvas = tk.Canvas(self.root, cursor="cross", bg='black', highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        self.start_x = None
        self.start_y = None
        self.rect = None
        
        # Mouse bindings
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        
        # Allow closing with Escape key
        self.root.bind("<Escape>", lambda e: self.root.destroy())
    
    def on_press(self, event):
        """Start drawing rectangle when left mouse button is pressed"""
        self.start_x = event.x
        self.start_y = event.y
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y, 
                                                 outline='red', width=3)
    
    def on_drag(self, event):
        """Update rectangle while dragging mouse"""
        self.canvas.coords(self.rect, self.start_x, self.start_y, event.x, event.y)
    
    def on_release(self, event):
        """Capture selected region and run OCR when mouse is released"""
        x1 = min(self.start_x, event.x)
        y1 = min(self.start_y, event.y)
        x2 = max(self.start_x, event.x)
        y2 = max(self.start_y, event.y)
        
        # Ignore very small selections
        if x2 - x1 < 50 or y2 - y1 < 20:
            self.root.destroy()
            return
        
        # Take screenshot of selected region only
        with mss.mss() as sct:
            monitor = {"top": y1, "left": x1, "width": x2 - x1, "height": y2 - y1}
            screenshot = sct.grab(monitor)
            img = np.array(screenshot)
        
        # Preprocess and run OCR
        processed = preprocess_image(img)
        result = reader.readtext(processed, detail=0, paragraph=True)
        
        text = "\n\n".join(result).strip()
        
        if text:
            pyperclip.copy(text)
            print(f"✅ Text copied to clipboard! ({len(text)} characters)")
            print("-" * 60)
            print(text[:700] + ("..." if len(text) > 700 else ""))
            print("-" * 60)
        else:
            print("⚠️  No text detected.")
        
        # Close the selector window
        self.root.destroy()


def start_grab():
    """Start the region selection process"""
    print("🖱️  Select region with mouse (Click + Drag)...")
    selector = RegionSelector()
    selector.root.mainloop()


# Register global hotkey
keyboard.add_hotkey('win+shift+b', start_grab)

print("✅ Ready! Press Win + Shift + B to start grabbing text.\n")

# Keep the script running until Esc is pressed
try:
    keyboard.wait('esc')
except KeyboardInterrupt:
    print("\nProgram exiting...")
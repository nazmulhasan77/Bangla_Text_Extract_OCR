import easyocr
import pyperclip
import keyboard
import mss
import numpy as np
import cv2
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import threading

print("🚀 Bangla OCR Grabber - Full GUI Version")
print("Hotkeys: Win + Shift + B (Region) | Win + Shift + F (Full Screen)\n")

# Load EasyOCR
reader = easyocr.Reader(['bn', 'en'], gpu=False)

def preprocess_image(img_array):
    """Advanced preprocessing for Bangla"""
    if len(img_array.shape) == 3:
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = img_array

    h, w = gray.shape
    scale = 2.0 if max(h, w) < 1000 else 1.6
    gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    gray = cv2.fastNlMeansDenoising(gray, None, h=9, searchWindowSize=21, templateWindowSize=7)
    clahe = cv2.createCLAHE(clipLimit=3.5, tileGridSize=(8, 8))
    gray = clahe.apply(gray)

    binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY_INV, 11, 2)

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

    return binary


def run_ocr(img_array):
    """Run OCR and return text"""
    processed = preprocess_image(img_array)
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


class BanglaOCRApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Bangla OCR Grabber")
        self.root.geometry("900x700")
        self.root.configure(bg='#f0f0f0')

        self.create_gui()

        # Register hotkeys
        keyboard.add_hotkey('win+shift+b', self.start_region_grab)
        keyboard.add_hotkey('win+shift+f', self.capture_full_screen)

    def create_gui(self):
        # Title
        title = tk.Label(self.root, text="Bangla OCR Grabber", font=("Arial", 20, "bold"), bg='#f0f0f0')
        title.pack(pady=15)

        # Buttons Frame
        btn_frame = tk.Frame(self.root, bg='#f0f0f0')
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="📤 Upload Image", font=("Arial", 12), width=20, height=2,
                  command=self.upload_image).grid(row=0, column=0, padx=10)

        tk.Button(btn_frame, text="📸 Full Screen Capture", font=("Arial", 12), width=20, height=2,
                  command=self.capture_full_screen).grid(row=0, column=1, padx=10)

        tk.Button(btn_frame, text="🖱️ Region Select (Hotkey)", font=("Arial", 12), width=20, height=2,
                  command=self.start_region_grab).grid(row=0, column=2, padx=10)

        # Text Area
        tk.Label(self.root, text="Extracted Text:", font=("Arial", 12, "bold"), bg='#f0f0f0').pack(anchor="w", padx=20, pady=(20,5))
        
        self.text_area = tk.Text(self.root, height=18, font=("Consolas", 11), wrap=tk.WORD)
        self.text_area.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)

        # Bottom Buttons
        bottom_frame = tk.Frame(self.root, bg='#f0f0f0')
        bottom_frame.pack(pady=10)

        tk.Button(bottom_frame, text="📋 Copy to Clipboard", font=("Arial", 11), bg="#4CAF50", fg="white",
                  command=self.copy_to_clipboard).pack(side=tk.LEFT, padx=10)

        tk.Button(bottom_frame, text="🗑️ Clear", font=("Arial", 11), command=self.clear_text).pack(side=tk.LEFT, padx=10)

        tk.Button(bottom_frame, text="Exit", font=("Arial", 11), bg="#f44336", fg="white",
                  command=self.root.quit).pack(side=tk.RIGHT, padx=10)

        # Status
        self.status = tk.Label(self.root, text="Ready | Press Win+Shift+B for region select", 
                              bg='#f0f0f0', fg="gray")
        self.status.pack(pady=8)

    def upload_image(self):
        file_path = filedialog.askopenfilename(
            title="Select Image",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp *.tiff")]
        )
        if not file_path:
            return

        try:
            self.status.config(text="Processing image...")
            self.root.update()

            # Open and convert image
            pil_img = Image.open(file_path).convert("RGB")
            img_array = np.array(pil_img)

            text = run_ocr(img_array)

            if text:
                self.text_area.delete(1.0, tk.END)
                self.text_area.insert(tk.END, text)
                pyperclip.copy(text)
                self.status.config(text=f"✅ Done! {len(text)} characters copied to clipboard")
            else:
                self.status.config(text="⚠️ No text detected in the image")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to process image:\n{str(e)}")

    def capture_full_screen(self):
        threading.Thread(target=self._full_screen_thread, daemon=True).start()

    def _full_screen_thread(self):
        self.status.config(text="Capturing full screen...")
        self.root.update()

        try:
            with mss.mss() as sct:
                monitor = sct.monitors[0]
                screenshot = sct.grab(monitor)
                img = np.array(screenshot)

            text = run_ocr(img)

            if text:
                self.root.after(0, self._update_text_area, text)
            else:
                self.root.after(0, lambda: self.status.config(text="⚠️ No text detected on screen"))
        except Exception as e:
            self.root.after(0, lambda: self.status.config(text=f"Error: {str(e)}"))

    def _update_text_area(self, text):
        self.text_area.delete(1.0, tk.END)
        self.text_area.insert(tk.END, text)
        pyperclip.copy(text)
        self.status.config(text=f"✅ Full Screen Captured! ({len(text)} characters copied)")

    def start_region_grab(self):
        threading.Thread(target=self._region_grab_thread, daemon=True).start()

    def _region_grab_thread(self):
        self.status.config(text="Waiting for region selection...")
        self.root.update()

        class TempSelector:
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
                self.rect = self.canvas.create_rectangle(event.x, event.y, event.x, event.y,
                                                         outline='#00ff00', width=3)
            
            def on_drag(self, event):
                if self.rect:
                    self.canvas.coords(self.rect, 
                                       self.start_x - self.root.winfo_rootx(),
                                       self.start_y - self.root.winfo_rooty(),
                                       event.x, event.y)
            
            def on_release(self, event):
                left = min(self.start_x, event.x_root)
                top = min(self.start_y, event.y_root)
                width = abs(event.x_root - self.start_x)
                height = abs(event.y_root - self.start_y)
                
                if width < 80 or height < 40:
                    self.root.destroy()
                    return
                
                with mss.mss() as sct:
                    monitor = {"left": left, "top": top, "width": width, "height": height}
                    screenshot = sct.grab(monitor)
                    img = np.array(screenshot)
                
                text = run_ocr(img)
                
                if text:
                    self.root.after(0, lambda t=text: self.update_main(t))
                self.root.destroy()
            
            def update_main(self, text):
                app.text_area.delete(1.0, tk.END)
                app.text_area.insert(tk.END, text)
                pyperclip.copy(text)
                app.status.config(text=f"✅ Region Captured! ({len(text)} characters copied)")
        
        TempSelector().root.mainloop()

    def copy_to_clipboard(self):
        text = self.text_area.get(1.0, tk.END).strip()
        if text:
            pyperclip.copy(text)
            self.status.config(text="✅ Text copied to clipboard")
        else:
            self.status.config(text="Nothing to copy")

    def clear_text(self):
        self.text_area.delete(1.0, tk.END)
        self.status.config(text="Text cleared")

    def run(self):
        self.root.mainloop()


# =============== Start the App ===============
if __name__ == "__main__":
    app = BanglaOCRApp()
    app.run()
import sys
import os
import base64
from PIL import Image
from PyQt6.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, 
                             QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, 
                             QLineEdit, QPushButton, QTextEdit, QRadioButton, 
                             QButtonGroup, QFileDialog, QMessageBox, QStatusBar)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont


DELIMITER = "<<<END_OF_STEGO_DATA>>>"

def _data_to_binary(data):
    if isinstance(data, str):
        return ''.join(format(ord(char), '08b') for char in data)
    elif isinstance(data, bytes):
        return ''.join(format(byte, '08b') for byte in data)
    else:
        raise TypeError("نوع داده پشتیبانی نمی شود")

def _binary_to_data(binary_string):
    byte_array = bytearray()
    for i in range(0, len(binary_string), 8):
        byte = binary_string[i:i+8]
        byte_array.append(int(byte, 2))
    return bytes(byte_array)

def hide_data_in_image(image_path, data, output_path):
    try:
        image = Image.open(image_path)
        img = image.convert("RGB")
    except Exception as e:
        raise ValueError(f"خطا در باز کردن تصویر: {e}")

    binary_data = _data_to_binary(data)
    data_len = len(binary_data)
    
    if data_len > img.width * img.height * 3:
        raise ValueError("داده برای پنهان شدن در این تصویر بیش از حد بزرگ است.")

    data_index = 0
    pixels = img.load()

    for y in range(img.height):
        for x in range(img.width):
            if data_index < data_len:
                r, g, b = pixels[x, y]
                if data_index < data_len: r = (r & ~1) | int(binary_data[data_index]); data_index += 1
                if data_index < data_len: g = (g & ~1) | int(binary_data[data_index]); data_index += 1
                if data_index < data_len: b = (b & ~1) | int(binary_data[data_index]); data_index += 1
                pixels[x, y] = (r, g, b)
            else:
                break
        if data_index >= data_len:
            break

    img.save(output_path)
    return True

def extract_data_from_image(image_path):
    try:
        image = Image.open(image_path)
        img = image.convert("RGB")
    except Exception as e:
        raise ValueError(f"خطا در باز کردن تصویر: {e}")

    binary_data = ""
    pixels = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b = pixels[x, y]
            binary_data += str(r & 1) + str(g & 1) + str(b & 1)

    delimiter_binary = _data_to_binary(DELIMITER)
    delimiter_index = binary_data.find(delimiter_binary)
    
    if delimiter_index == -1:
        raise ValueError("هیچ داده مخفی‌ای در این تصویر یافت نشد.")

    binary_data = binary_data[:delimiter_index]
    return _binary_to_data(binary_data).decode('utf-8')


class StegoApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.extracted_file_data = None
        self.extracted_filename = None
        
        try:
            font = QFont("B Nazanin", 11)
            QApplication.instance().setFont(font)
        except Exception:
            print("فونت B Nazanin یافت نشد. از فونت پیش‌فرض استفاده می‌شود.")

        self.setWindowTitle("ITShield-StegoPy")
        self.setGeometry(200, 200, 750, 600)

        self.setup_ui()
        self.statusBar().showMessage("آماده به کار")

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)

        self.create_hide_tab()
        self.create_extract_tab()

    def create_hide_tab(self):
        tab = QWidget()
        layout = QGridLayout(tab)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # تصویر اصلی
        layout.addWidget(QLabel("تصویر اصلی:"), 0, 0)
        self.hide_image_path = QLineEdit()
        self.hide_image_path.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.hide_image_path, 0, 1)
        browse_img_btn = QPushButton("انتخاب تصویر")
        browse_img_btn.clicked.connect(lambda: self.browse_file(self.hide_image_path, "image"))
        layout.addWidget(browse_img_btn, 0, 2)

        # نوع محتوا
        layout.addWidget(QLabel("نوع محتوای مخفی:"), 1, 0)
        radio_group = QButtonGroup(self)
        self.radio_text = QRadioButton("متن")
        self.radio_file = QRadioButton("فایل")
        self.radio_text.setChecked(True)
        radio_group.addButton(self.radio_text)
        radio_group.addButton(self.radio_file)
        self.radio_text.toggled.connect(self.toggle_content_input)
        layout.addWidget(self.radio_text, 1, 1)
        layout.addWidget(self.radio_file, 1, 2)

        # ورودی محتوا - متن
        self.hide_textbox = QTextEdit()
        self.hide_textbox.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.hide_textbox, 2, 0, 1, 3)

        # ورودی محتوا - فایل
        self.hide_file_path = QLineEdit()
        self.hide_file_path.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.hide_file_path.setDisabled(True)
        layout.addWidget(self.hide_file_path, 2, 0, 1, 2)
        self.browse_file_btn = QPushButton("انتخاب فایل") 
        self.browse_file_btn.clicked.connect(lambda: self.browse_file(self.hide_file_path, "file"))
        self.browse_file_btn.setDisabled(True)
        layout.addWidget(self.browse_file_btn, 2, 2)
        
        # تصویر خروجی
        layout.addWidget(QLabel("تصویر خروجی:"), 3, 0)
        self.hide_output_path = QLineEdit()
        self.hide_output_path.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.hide_output_path, 3, 1)
        save_img_btn = QPushButton("ذخیره در مسیر...")
        save_img_btn.clicked.connect(lambda: self.save_file_dialog(self.hide_output_path, "image"))
        layout.addWidget(save_img_btn, 3, 2)

        hide_btn = QPushButton("پنهان کن")
        hide_btn.setStyleSheet("QPushButton { font-size: 16px; font-weight: bold; background-color: #4CAF50; color: white; }")
        hide_btn.clicked.connect(self.perform_hide)
        layout.addWidget(hide_btn, 4, 0, 1, 3, Qt.AlignmentFlag.AlignCenter)

        self.tab_widget.addTab(tab, "پنهان‌سازی")

    def create_extract_tab(self):
        tab = QWidget()
        layout = QGridLayout(tab)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        layout.addWidget(QLabel("تصویر حاوی اطلاعات مخفی:"), 0, 0)
        self.extract_image_path = QLineEdit()
        self.extract_image_path.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.extract_image_path, 0, 1)
        browse_btn = QPushButton("انتخاب تصویر")
        browse_btn.clicked.connect(lambda: self.browse_file(self.extract_image_path, "image"))
        layout.addWidget(browse_btn, 0, 2)

        extract_btn = QPushButton("استخراج کن")
        extract_btn.setStyleSheet("QPushButton { font-size: 16px; font-weight: bold; background-color: #FF9800; color: white; }")
        extract_btn.clicked.connect(self.perform_extract)
        layout.addWidget(extract_btn, 1, 0, 1, 3, Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(QLabel("نتیجه:"), 2, 0)
        self.extract_result_textbox = QTextEdit()
        self.extract_result_textbox.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.extract_result_textbox.setReadOnly(True)
        layout.addWidget(self.extract_result_textbox, 3, 0, 1, 3)

        self.save_file_button = QPushButton("ذخیره فایل استخراج شده")
        self.save_file_button.setEnabled(False)
        self.save_file_button.clicked.connect(self.save_extracted_file)
        layout.addWidget(self.save_file_button, 4, 0, 1, 3, Qt.AlignmentFlag.AlignCenter)

        self.tab_widget.addTab(tab, "استخراج")

    def toggle_content_input(self):
        is_text_selected = self.radio_text.isChecked()
        self.hide_textbox.setEnabled(is_text_selected)
        self.hide_file_path.setEnabled(not is_text_selected)
        self.browse_file_btn.setEnabled(not is_text_selected) 

    def browse_file(self, entry_widget, file_type):
        if file_type == "image":
            path, _ = QFileDialog.getOpenFileName(self, "انتخاب تصویر", "", "Image Files (*.png *.jpg *.jpeg *.bmp)")
        else:
            path, _ = QFileDialog.getOpenFileName(self, "انتخاب فایل")
        if path:
            entry_widget.setText(path)

    def save_file_dialog(self, entry_widget, file_type):
        path, _ = QFileDialog.getSaveFileName(self, "ذخیره فایل", "secret_image.png", "PNG Files (*.png);;JPEG Files (*.jpg);;All Files (*.*)")
        if path:
            entry_widget.setText(path)

    def perform_hide(self):
        self.statusBar().showMessage("در حال پنهان‌سازی...")
        try:
            image_path = self.hide_image_path.text()
            output_path = self.hide_output_path.text()
            if not image_path or not output_path:
                raise ValueError("لطفا مسیر تصویر اصلی و خروجی را مشخص کنید.")

            if self.radio_text.isChecked():
                text_content = self.hide_textbox.toPlainText().strip()
                if not text_content:
                    raise ValueError("متن برای پنهان‌سازی وارد نشده است.")
                payload = f"TEXT:{text_content}{DELIMITER}"
            else:
                file_path = self.hide_file_path.text()
                if not file_path:
                    raise ValueError("فایلی برای پنهان‌سازی انتخاب نشده است.")
                with open(file_path, "rb") as f:
                    file_content = f.read()
                filename = os.path.basename(file_path)
                encoded_content = base64.b64encode(file_content).decode('utf-8')
                payload = f"FILE:{filename}:{encoded_content}{DELIMITER}"
            
            hide_data_in_image(image_path, payload, output_path)
            self.statusBar().showMessage("عملیات با موفقیت انجام شد!")
            # <<< اصلاح: پیام هشدار اضافه شد
            QMessageBox.warning(self, "موفقیت", "اطلاعات با موفقیت در تصویر پنهان شد.\n\nمهم: برای حفظ داده مخفی، حتماً تصویر را با فرمت PNG ذخیره کنید و آن را به JPEG تبدیل نکنید.")

        except Exception as e:
            self.statusBar().showMessage("خطا!")
            QMessageBox.critical(self, "خطا", str(e))

    def perform_extract(self):
        self.statusBar().showMessage("در حال استخراج...")
        self.save_file_button.setEnabled(False)
        self.extract_result_textbox.clear()
        try:
            image_path = self.extract_image_path.text()
            if not image_path:
                raise ValueError("لطفا مسیر تصویر را مشخص کنید.")
            
            extracted_payload = extract_data_from_image(image_path)
            
            if extracted_payload.startswith("TEXT:"):
                text_content = extracted_payload[5:]
                self.extract_result_textbox.setPlainText(text_content)
                self.statusBar().showMessage("متن با موفقیت استخراج شد.")

            elif extracted_payload.startswith("FILE:"):
                file_data_with_delim = extracted_payload[5:]
                file_data = file_data_with_delim.split(DELIMITER)[0]
                parts = file_data.split(":", 1)
                if len(parts) < 2: raise ValueError("فرمت فایل مخفی شده نامعتبر است.")
                
                filename = parts[0]
                encoded_content = parts[1]
                
                self.extracted_file_data = base64.b64decode(encoded_content)
                self.extracted_filename = filename
                
                self.extract_result_textbox.setPlainText(f"فایل '{filename}' پیدا شد.\nبرای ذخیره آن روی دکمه زیر کلیک کنید.")
                self.save_file_button.setEnabled(True)
                self.statusBar().showMessage("فایل با موفقیت استخراج شد. آماده ذخیره‌سازی.")
            else:
                raise ValueError("فرمت داده مخفی شده نامعتبر است.")

        except Exception as e:
            self.statusBar().showMessage("خطا!")
            QMessageBox.critical(self, "خطا", str(e))

    def save_extracted_file(self):
        if self.extracted_file_data and self.extracted_filename:
            path, _ = QFileDialog.getSaveFileName(self, "ذخیره فایل استخراج شده", self.extracted_filename)
            if path:
                with open(path, "wb") as f:
                    f.write(self.extracted_file_data)
                self.statusBar().showMessage(f"فایل با موفقیت در {path} ذخیره شد.")
                QMessageBox.information(self, "موفقیت", "فایل با موفقیت ذخیره شد.")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = StegoApp()
    window.show()
    sys.exit(app.exec())
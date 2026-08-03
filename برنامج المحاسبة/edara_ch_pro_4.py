import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import sqlite3
import hashlib
import datetime
import qrcode
import io
import random
import string
from PIL import Image, ImageTk, ImageDraw, ImageFont
import os
import json
from datetime import datetime, timedelta
import tempfile
import win32print
import win32ui
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle
import shutil
import subprocess
import sys
import threading
import time

# =========================
# الثوابت والإعدادات العامة
# =========================
DB_FILE = "edara_ultimate_complete.db"
BARCODES_DIR = "barcodes"
INVOICES_DIR = "invoices"
BACKUP_DIR = "backups"

# ألوان التطبيق المحسنة
COLORS = {
    'primary': '#1976D2',      # أزرق رئيسي
    'primary_light': '#42A5F5', # أزرق فاتح
    'primary_dark': '#0D47A1',  # أزرق غامق
    'secondary': '#FF6F00',     # برتقالي
    'success': '#2E7D32',       # أخضر
    'danger': '#C62828',        # أحمر
    'warning': '#E65100',       # برتقالي محذّر
    'info': '#00695C',          # تركواز
    'sidebar_bg': '#1A237E',    # خلفية الشريط الجانبي
    'sidebar_hover': '#283593', # Hover الشريط الجانبي
    'content_bg': '#F5F7FA',    # خلفية المحتوى
    'card_bg': '#FFFFFF',       # خلفية البطاقات
    'text_primary': '#1A237E',  # النص الرئيسي
    'text_secondary': '#546E7A', # النص الثانوي
    'border': '#E0E0E0',        # الحدود
    'shadow': '#BDBDBD',        # الظل
    'white': '#FFFFFF',         # أبيض
    'black': '#212121',         # أسود
    'gray_light': '#F5F5F5',    # رمادي فاتح
    'gray': '#9E9E9E',          # رمادي
    'gold': '#FFD700',          # ذهبي للشعار
}

# تحسين دالة الطباعة
FONT_FAMILY = "Segoe UI"
FONT_SIZES = {
    'h1': 24,
    'h2': 18,
    'h3': 14,
    'body': 11,
    'small': 9,
    'button': 11,
}

# =========================
# إنشاء المجلدات
# =========================
for directory in [BARCODES_DIR, INVOICES_DIR, BACKUP_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)

# =========================
# تهيئة قاعدة البيانات
# =========================
def init_db():
    if os.path.exists(DB_FILE):
        try:
            backup_file = f"{BACKUP_DIR}/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            shutil.copy2(DB_FILE, backup_file)
        except:
            pass

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        pwd_hash TEXT NOT NULL,
        roles TEXT NOT NULL,
        created_date TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS suppliers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        company TEXT,
        phone TEXT,
        email TEXT,
        address TEXT,
        notes TEXT,
        created_date TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        barcode TEXT UNIQUE NOT NULL,
        buy_price REAL NOT NULL,
        sell_price REAL NOT NULL,
        quantity INTEGER DEFAULT 0,
        min_quantity INTEGER DEFAULT 10,
        category TEXT,
        supplier_id INTEGER,
        barcode_image TEXT,
        description TEXT,
        created_date TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_date TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(supplier_id) REFERENCES suppliers(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS sales(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        qty INTEGER NOT NULL,
        price REAL NOT NULL,
        total REAL NOT NULL,
        profit REAL NOT NULL,
        sale_date TEXT DEFAULT CURRENT_TIMESTAMP,
        cashier_name TEXT,
        payment_method TEXT DEFAULT 'cash',
        invoice_number TEXT,
        FOREIGN KEY(product_id) REFERENCES products(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS customers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        email TEXT,
        address TEXT,
        gmail TEXT,
        created_date TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS alerts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        alert_type TEXT NOT NULL,
        message TEXT NOT NULL,
        alert_date TEXT DEFAULT CURRENT_TIMESTAMP,
        resolved BOOLEAN DEFAULT FALSE,
        FOREIGN KEY(product_id) REFERENCES products(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS invoices(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_number TEXT UNIQUE NOT NULL,
        total_amount REAL NOT NULL,
        tax_amount REAL DEFAULT 0,
        discount_amount REAL DEFAULT 0,
        final_amount REAL NOT NULL,
        customer_id INTEGER,
        customer_name TEXT,
        sale_date TEXT DEFAULT CURRENT_TIMESTAMP,
        cashier_name TEXT,
        payment_method TEXT DEFAULT 'cash',
        notes TEXT,
        printed BOOLEAN DEFAULT FALSE,
        FOREIGN KEY(customer_id) REFERENCES customers(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS invoice_items(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_number TEXT NOT NULL,
        product_id INTEGER NOT NULL,
        product_name TEXT NOT NULL,
        qty INTEGER NOT NULL,
        price REAL NOT NULL,
        total REAL NOT NULL,
        profit REAL NOT NULL,
        FOREIGN KEY(invoice_number) REFERENCES invoices(invoice_number),
        FOREIGN KEY(product_id) REFERENCES products(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS inventory_logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        change_type TEXT NOT NULL,
        old_quantity INTEGER NOT NULL,
        new_quantity INTEGER NOT NULL,
        change_amount INTEGER NOT NULL,
        reason TEXT,
        created_date TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT,
        FOREIGN KEY(product_id) REFERENCES products(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS returns(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_number TEXT NOT NULL,
        product_id INTEGER NOT NULL,
        qty INTEGER NOT NULL,
        price REAL NOT NULL,
        total REAL NOT NULL,
        reason TEXT NOT NULL,
        return_date TEXT DEFAULT CURRENT_TIMESTAMP,
        processed_by TEXT,
        status TEXT DEFAULT 'معلق',
        FOREIGN KEY(product_id) REFERENCES products(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS discounts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER,
        discount_type TEXT NOT NULL,
        value REAL NOT NULL,
        start_date TEXT,
        end_date TEXT,
        is_active BOOLEAN DEFAULT TRUE,
        created_date TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS notifications(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        notification_type TEXT NOT NULL,
        is_read BOOLEAN DEFAULT FALSE,
        created_date TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS settings(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        setting_key TEXT UNIQUE NOT NULL,
        setting_value TEXT NOT NULL,
        description TEXT,
        updated_date TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS printed_invoices(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_number TEXT NOT NULL,
        print_date TEXT DEFAULT CURRENT_TIMESTAMP,
        printed_by TEXT,
        print_count INTEGER DEFAULT 1
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS daily_expenses(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        expense_type TEXT NOT NULL,
        amount REAL NOT NULL,
        description TEXT,
        expense_date TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS balance_transactions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        balance_type TEXT NOT NULL,
        start_balance REAL,
        end_balance REAL,
        sold_amount REAL,
        profit REAL,
        transaction_date TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS daily_sessions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_date TEXT UNIQUE,
        start_cash REAL DEFAULT 0,
        end_cash REAL DEFAULT 0,
        total_sales REAL DEFAULT 0,
        total_expenses REAL DEFAULT 0,
        total_profit REAL DEFAULT 0,
        net_profit REAL DEFAULT 0,
        is_closed BOOLEAN DEFAULT FALSE,
        closed_by TEXT
    )""")

    add_initial_data(c)
    conn.commit()
    conn.close()

def add_initial_data(cursor):
    try:
        admin_hash = hashlib.sha256("1234".encode()).hexdigest()
        cursor.execute(
            "INSERT INTO users (username, pwd_hash, roles) VALUES (?, ?, ?)",
            ("admin", admin_hash, "Admin,Inventory,Reports,Cashier"),
        )
    except:
        pass

    settings_data = [
        ("store_name", "مركز صيانة الهواتف", "اسم المتجر"),
        ("store_address", "القاهرة - مصر", "عنوان المتجر"),
        ("store_phone", "0123456789", "هاتف المتجر"),
        ("tax_rate", "14", "نسبة الضريبة"),
        ("currency", "ج.م", "العملة"),
        ("return_days", "7", "أيام السماح بالمرتجعات"),
        ("low_stock_threshold", "5", "حد التنبيه للمخزون المنخفض"),
        ("printer_name", "XP-80", "اسم الطابعة"),
        ("invoice_footer", "شكراً لزيارتكم - تفضلوا بالزيارة مرة أخرى", "تذييل الفاتورة"),
        ("balance_buy_price", "1060", "سعر شراء الرصيد (لـ 1000 وحدة)"),
        ("balance_sell_price", "1200", "سعر بيع الرصيد (لـ 1000 وحدة)"),
        ("auto_reset_daily", "True", "تصفير يومي تلقائي"),
        ("company_name", "شركة الهواتف الذكية", "اسم الشركة"),
        ("company_phone", "0123456789", "هاتف الشركة"),
        ("company_address", "القاهرة - مصر", "عنوان الشركة"),
        ("vat_number", "123456789", "الرقم الضريبي"),
        ("repair_fee", "50", "رسوم الصيانة الأساسية"),
        ("warranty_period", "30", "فترة الضمان (أيام)"),
    ]

    for setting in settings_data:
        try:
            cursor.execute(
                "INSERT INTO settings (setting_key, setting_value, description) VALUES (?, ?, ?)",
                setting,
            )
        except:
            pass

# =========================
# دوال مساعدة
# =========================
def db_exec(query, params=(), fetch=False):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(query, params)
    data = c.fetchall() if fetch else None
    conn.commit()
    conn.close()
    return data

def hash_pwd(p):
    return hashlib.sha256(p.encode()).hexdigest()

def generate_barcode():
    while True:
        barcode_num = "".join(random.choices(string.digits, k=13))
        existing = db_exec(
            "SELECT id FROM products WHERE barcode=?", (barcode_num,), True
        )
        if not existing:
            return barcode_num

def create_simple_barcode(barcode_num, product_name):
    try:
        width = 300
        height = 120
        img = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(img)

        x = 10
        for char in barcode_num:
            binary = bin(int(char))[2:].zfill(4)
            for bit in binary:
                if bit == "1":
                    draw.rectangle([x, 20, x + 2, 80], fill="black")
                x += 3

        try:
            font = ImageFont.truetype("arial.ttf", 12)
        except:
            font = ImageFont.load_default()

        draw.text((width // 2 - 60, 85), barcode_num, fill="black", font=font)
        draw.text((10, 5), product_name[:25], fill="black", font=font)

        filename = f"{barcode_num}.png"
        filepath = os.path.join(BARCODES_DIR, filename)
        img.save(filepath)

        return filepath
    except Exception as e:
        print(f"Error creating barcode: {e}")
        return None

def create_styled_button(parent, text, command, color=COLORS['primary'], width=15, height=1):
    """إنشاء زر بتصميم محسن"""
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=color,
        fg='white',
        font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
        relief='flat',
        padx=15,
        pady=10,
        cursor='hand2',
        activebackground=color,
        activeforeground='white',
        bd=0,
        width=width,
        height=height
    )
    return btn

def create_styled_treeview(parent, columns, headings, height=15, column_widths=None):
    """إنشاء جدول بتصميم محسن"""
    tree = ttk.Treeview(parent, columns=columns, show='headings', height=height)
    
    style = ttk.Style()
    style.theme_use('clam')
    style.configure('Treeview', 
                   background='white',
                   foreground='#212121',
                   font=(FONT_FAMILY, FONT_SIZES['body']),
                   rowheight=30)
    style.configure('Treeview.Heading',
                   background=COLORS['primary'],
                   foreground='white',
                   font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
                   relief='flat')
    style.map('Treeview',
              background=[('selected', COLORS['primary_light'])],
              foreground=[('selected', 'white')])
    
    for i, col in enumerate(columns):
        tree.heading(col, text=headings[col])
        if column_widths and i < len(column_widths):
            tree.column(col, width=column_widths[i], anchor='center')
        else:
            tree.column(col, width=120, anchor='center')
    
    return tree

def create_card(parent, title, value, icon, color=COLORS['primary']):
    """إنشاء بطاقة إحصائية محسنة"""
    card = tk.Frame(
        parent,
        bg='white',
        relief='flat',
        bd=0,
        highlightthickness=1,
        highlightcolor=COLORS['border']
    )
    
    # أيقونة البطاقة
    icon_label = tk.Label(
        card,
        text=icon,
        font=('Segoe UI', 24),
        bg='white',
        fg=color
    )
    icon_label.pack(anchor='w', padx=15, pady=(12, 0))
    
    # القيمة
    value_label = tk.Label(
        card,
        text=str(value),
        font=(FONT_FAMILY, FONT_SIZES['h2'], 'bold'),
        bg='white',
        fg=COLORS['text_primary']
    )
    value_label.pack(anchor='w', padx=15, pady=(2, 0))
    
    # العنوان
    title_label = tk.Label(
        card,
        text=title,
        font=(FONT_FAMILY, FONT_SIZES['small']),
        bg='white',
        fg=COLORS['text_secondary']
    )
    title_label.pack(anchor='w', padx=15, pady=(2, 15))
    
    return card

def print_invoice(invoice_data, items):
    try:
        temp_pdf = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        pdf_path = temp_pdf.name
        temp_pdf.close()

        c = canvas.Canvas(pdf_path, pagesize=A4)
        width, height = A4

        store_name = db_exec(
            "SELECT setting_value FROM settings WHERE setting_key='store_name'",
            fetch=True,
        )[0][0]
        store_address = db_exec(
            "SELECT setting_value FROM settings WHERE setting_key='store_address'",
            fetch=True,
        )[0][0]
        store_phone = db_exec(
            "SELECT setting_value FROM settings WHERE setting_key='store_phone'",
            fetch=True,
        )[0][0]
        currency = db_exec(
            "SELECT setting_value FROM settings WHERE setting_key='currency'",
            fetch=True,
        )[0][0]
        company_name = db_exec(
            "SELECT setting_value FROM settings WHERE setting_key='company_name'",
            fetch=True,
        )[0][0]
        vat_number = db_exec(
            "SELECT setting_value FROM settings WHERE setting_key='vat_number'",
            fetch=True,
        )[0][0]

        c.setFont("Helvetica-Bold", 18)
        c.setFillColor(colors.darkblue)
        c.drawString(50, height - 50, company_name)

        c.setFont("Helvetica", 10)
        c.setFillColor(colors.black)
        c.drawString(50, height - 70, store_name)
        c.drawString(50, height - 85, store_address)
        c.drawString(50, height - 100, f"هاتف: {store_phone}")
        c.drawString(50, height - 115, f"الرقم الضريبي: {vat_number}")

        c.setFont("Helvetica-Bold", 14)
        c.setFillColor(colors.darkred)
        c.drawString(400, height - 50, "فاتورة بيع / صيانة")

        c.setFont("Helvetica", 10)
        c.setFillColor(colors.black)
        c.drawString(400, height - 70, f"رقم الفاتورة: {invoice_data['invoice_number']}")
        c.drawString(400, height - 85, f"التاريخ: {invoice_data['sale_date']}")
        c.drawString(400, height - 100, f"الكاشير: {invoice_data['cashier_name']}")
        c.drawString(400, height - 115, f"العميل: {invoice_data['customer_name']}")

        c.line(50, height - 130, width - 50, height - 130)

        y_position = height - 160
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(colors.darkblue)
        c.drawString(50, y_position, "المنتج")
        c.drawString(250, y_position, "الكمية")
        c.drawString(320, y_position, "السعر")
        c.drawString(400, y_position, "الإجمالي")

        y_position -= 20
        c.line(50, y_position, width - 50, y_position)

        c.setFont("Helvetica", 9)
        c.setFillColor(colors.black)
        for item in items:
            y_position -= 18
            if y_position < 100:
                c.showPage()
                y_position = height - 50
            c.drawString(50, y_position, item["name"][:30])
            c.drawString(250, y_position, str(item["qty"]))
            c.drawString(320, y_position, f"{item['price']:.2f}")
            c.drawString(400, y_position, f"{item['total']:.2f}")

        y_position -= 20
        c.line(50, y_position, width - 50, y_position)

        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(colors.black)
        
        total_amount = invoice_data['total_amount']
        tax_amount = invoice_data['tax_amount']
        discount_amount = invoice_data['discount_amount']
        final_amount = invoice_data['final_amount']
        
        c.drawString(320, y_position - 25, f"المجموع: {total_amount:.2f} {currency}")
        c.drawString(320, y_position - 42, f"الضريبة ({invoice_data.get('tax_rate', 14)}%): {tax_amount:.2f} {currency}")
        c.drawString(320, y_position - 59, f"الخصم: {discount_amount:.2f} {currency}")

        c.setFont("Helvetica-Bold", 14)
        c.setFillColor(colors.darkgreen)
        c.drawString(320, y_position - 80, f"المبلغ النهائي: {final_amount:.2f} {currency}")

        c.setFont("Helvetica", 10)
        c.setFillColor(colors.black)
        c.drawString(50, y_position - 25, f"طريقة الدفع: {invoice_data['payment_method']}")

        footer = db_exec(
            "SELECT setting_value FROM settings WHERE setting_key='invoice_footer'",
            fetch=True,
        )[0][0]
        c.setFont("Helvetica-Oblique", 8)
        c.setFillColor(colors.gray)
        c.drawString(200, 50, footer)
        c.drawString(200, 35, "شكراً لزيارتكم - مع تحيات شركة الهواتف الذكية")

        try:
            qr = qrcode.make(f"INV:{invoice_data['invoice_number']}")
            qr_path = tempfile.NamedTemporaryFile(suffix=".png", delete=False).name
            qr.save(qr_path)
            c.drawImage(qr_path, width - 120, 50, width=60, height=60)
            os.unlink(qr_path)
        except:
            pass

        c.save()

        try:
            printer_setting = db_exec(
                "SELECT setting_value FROM settings WHERE setting_key='printer_name'",
                fetch=True,
            )
            printer_name = (
                printer_setting[0][0]
                if printer_setting
                else win32print.GetDefaultPrinter()
            )

            try:
                import win32api
                win32api.ShellExecute(0, "print", pdf_path, f'"{printer_name}"', ".", 0)
            except:
                subprocess.run(
                    ["start", "/b", "print", "/d:" + printer_name, pdf_path],
                    shell=True,
                    capture_output=True,
                )

            db_exec(
                "UPDATE invoices SET printed = TRUE WHERE invoice_number = ?",
                (invoice_data["invoice_number"],),
            )

            db_exec(
                "INSERT INTO printed_invoices (invoice_number, printed_by) VALUES (?, ?)",
                (invoice_data["invoice_number"], invoice_data["cashier_name"]),
            )

            try:
                os.unlink(pdf_path)
            except:
                pass

            return True
        except:
            os.startfile(pdf_path)
            return True

    except Exception as e:
        messagebox.showerror(
            "خطأ في الطباعة", f"تعذر طباعة الفاتورة: {str(e)}\nتم حفظ الفاتورة كملف PDF"
        )
        return False

# =========================
# نافذة تسجيل الدخول المحسنة
# =========================
class LoginWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("تسجيل الدخول - نظام صيانة الهواتف")
        self.root.geometry("520x500")
        self.root.resizable(False, False)
        self.center_window()
        self.setup_shortcuts()
        self.create_widgets()

    def center_window(self):
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def setup_shortcuts(self):
        self.root.bind("<F1>", lambda e: self.show_shortcuts())
        self.root.bind("<Control-n>", lambda e: self.entry_user.focus())
        self.root.bind("<Control-p>", lambda e: self.entry_pwd.focus())
        self.root.bind("<F2>", lambda e: self.auto_fill_admin())
        self.root.bind("<Return>", lambda e: self.try_login())

    def create_widgets(self):
        main_frame = tk.Frame(self.root, bg=COLORS['white'])
        main_frame.pack(expand=True, fill="both")
        
        header_frame = tk.Frame(main_frame, bg=COLORS['primary'], height=120)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)
        
        icon_label = tk.Label(
            header_frame,
            text="📱",
            font=("Segoe UI", 48),
            bg=COLORS['primary'],
            fg=COLORS['white']
        )
        icon_label.pack(pady=(20, 0))
        
        title_label = tk.Label(
            header_frame,
            text="نظام صيانة الهواتف Pro",
            font=(FONT_FAMILY, FONT_SIZES['h2'], 'bold'),
            bg=COLORS['primary'],
            fg=COLORS['white']
        )
        title_label.pack()
        
        sub_label = tk.Label(
            header_frame,
            text="مركز صيانة ومستلزمات الهاتف",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['primary'],
            fg=COLORS['white']
        )
        sub_label.pack()
        
        content_frame = tk.Frame(main_frame, bg=COLORS['white'])
        content_frame.pack(fill="both", expand=True, padx=40, pady=30)
        
        tk.Label(
            content_frame,
            text="👤 اسم المستخدم",
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(anchor="w")
        
        self.entry_user = tk.Entry(
            content_frame,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['gray_light'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary'],
            highlightbackground=COLORS['border']
        )
        self.entry_user.pack(fill="x", pady=(5, 15), ipady=8)
        self.entry_user.focus()
        
        tk.Label(
            content_frame,
            text="🔑 كلمة المرور",
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(anchor="w")
        
        pwd_frame = tk.Frame(content_frame, bg=COLORS['white'])
        pwd_frame.pack(fill="x", pady=(5, 15))
        
        self.entry_pwd = tk.Entry(
            pwd_frame,
            show="●",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['gray_light'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary'],
            highlightbackground=COLORS['border']
        )
        self.entry_pwd.pack(side="left", fill="x", expand=True, ipady=8)
        
        self.show_pwd = False
        self.show_pwd_btn = tk.Button(
            pwd_frame,
            text="👁️",
            font=("Segoe UI", 12),
            bg=COLORS['gray_light'],
            fg=COLORS['text_secondary'],
            relief='flat',
            cursor='hand2',
            command=self.toggle_password_visibility
        )
        self.show_pwd_btn.pack(side="right", padx=(5, 0))
        
        login_btn = create_styled_button(
            content_frame,
            "🚀 تسجيل الدخول",
            self.try_login,
            COLORS['success'],
            width=20
        )
        login_btn.pack(fill="x", pady=(10, 15))
        
        info_frame = tk.Frame(content_frame, bg=COLORS['white'])
        info_frame.pack(fill="x")
        
        info_row = tk.Frame(info_frame, bg=COLORS['white'])
        info_row.pack()
        
        tk.Button(
            info_row,
            text="⚡ تعبئة تلقائية (F2)",
            command=self.auto_fill_admin,
            bg=COLORS['primary_light'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['small']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)
        
        tk.Label(
            info_row,
            text="|",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['border']
        ).pack(side="left")
        
        tk.Label(
            info_row,
            text="admin / 1234",
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_secondary']
        ).pack(side="left", padx=5)

    def toggle_password_visibility(self):
        self.show_pwd = not self.show_pwd
        if self.show_pwd:
            self.entry_pwd.config(show="")
            self.show_pwd_btn.config(text="🙈")
        else:
            self.entry_pwd.config(show="●")
            self.show_pwd_btn.config(text="👁️")

    def show_shortcuts(self):
        shortcuts = """
        🚀 اختصارات لوحة المفاتيح - تسجيل الدخول:
        
        F1 - عرض هذه الاختصارات
        F2 - تعبئة بيانات admin تلقائياً
        Ctrl+N - الانتقال إلى حقل اسم المستخدم
        Ctrl+P - الانتقال إلى حقل كلمة المرور
        Enter - تسجيل الدخول
        👁️ - إظهار/إخفاء كلمة المرور
        """
        messagebox.showinfo("اختصارات لوحة المفاتيح", shortcuts)

    def auto_fill_admin(self):
        self.entry_user.delete(0, tk.END)
        self.entry_user.insert(0, "admin")
        self.entry_pwd.delete(0, tk.END)
        self.entry_pwd.insert(0, "1234")
        self.entry_pwd.focus()

    def try_login(self):
        username = self.entry_user.get().strip()
        password = self.entry_pwd.get().strip()

        if not username or not password:
            messagebox.showerror("خطأ", "⚠️ يرجى إدخال اسم المستخدم وكلمة المرور")
            self.entry_pwd.focus()
            return

        password_hash = hash_pwd(password)
        result = db_exec(
            "SELECT username, roles FROM users WHERE username=? AND pwd_hash=?",
            (username, password_hash),
            True,
        )

        if result:
            self.root.destroy()
            MainApp(username, result[0][1].split(","))
        else:
            messagebox.showerror("خطأ", "❌ اسم المستخدم أو كلمة المرور غير صحيحة")
            self.entry_pwd.delete(0, tk.END)
            self.entry_pwd.focus()

    def run(self):
        self.root.mainloop()

# =========================
# التطبيق الرئيسي المحسن
# =========================
class MainApp:
    def __init__(self, username, roles):
        self.username = username
        self.roles = roles
        self.current_cart = {}
        self.sidebar_buttons = []
        self.active_button = None
        self.setup_main_window()
        self.setup_shortcuts()
        self.check_daily_reset()
        self.create_sidebar_and_content()
        self.show_home()

    def setup_main_window(self):
        self.root = tk.Tk()
        self.root.title(f"نظام صيانة الهواتف - {self.username}")
        self.root.geometry("1400x800")
        self.root.state("zoomed")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.configure(bg=COLORS['content_bg'])

        try:
            self.root.iconbitmap("icon.ico")
        except:
            pass

    def setup_shortcuts(self):
        self.root.bind("<F1>", lambda e: self.show_shortcuts())
        self.root.bind("<Control-n>", lambda e: self.quick_add_product())
        self.root.bind("<Control-q>", lambda e: self.quick_cashier())
        self.root.bind("<F5>", lambda e: self.refresh_data())
        self.root.bind("<Escape>", lambda e: self.show_home())
        self.root.bind("<Control-f>", lambda e: self.focus_search())
        self.root.bind("<Control-i>", lambda e: self.quick_inventory())
        self.root.bind("<Control-r>", lambda e: self.quick_returns())
        self.root.bind("<F2>", lambda e: self.quick_barcode_scan())
        self.root.bind("<F3>", lambda e: self.quick_print_invoice())
        self.root.bind("<F4>", lambda e: self.quick_save_invoice())
        self.root.bind("<Control-b>", lambda e: self.balance_management())
        self.root.bind("<Control-d>", lambda e: self.daily_expenses())
        self.root.bind("<Control-p>", lambda e: self.manage_invoices())

    def show_shortcuts(self):
        shortcuts = """
        🚀 اختصارات لوحة المفاتيح - نظام صيانة الهواتف:
        
        عام:
        F1 - عرض هذه المساعدة
        Ctrl+N - إضافة منتج جديد
        Ctrl+Q - فتح الكاشير السريع
        Ctrl+I - فتح جرد المخزون
        Ctrl+R - فتح المرتجعات
        Ctrl+B - إدارة الرصيد
        Ctrl+D - المصاريف اليومية
        Ctrl+P - إدارة الفواتير
        F5 - تحديث البيانات
        Esc - العودة للصفحة الرئيسية
        Ctrl+F - التركيز على البحث

        الكاشير:
        Enter - بحث عن منتج
        F2 - مسح الباركود السريع
        F3 - طباعة الفاتورة
        F4 - حفظ الفاتورة

        إدارة المنتجات:
        Ctrl+S - حفظ المنتج
        """
        messagebox.showinfo("اختصارات لوحة المفاتيح", shortcuts)

    def quick_add_product(self):
        if any(role in self.roles for role in ["Admin", "Inventory"]):
            self.add_product_dialog()
        else:
            messagebox.showwarning("صلاحية", "ليس لديك صلاحية إضافة منتجات")

    def quick_cashier(self):
        if any(role in self.roles for role in ["Admin", "Cashier"]):
            self.cashier_screen()
        else:
            messagebox.showwarning("صلاحية", "ليس لديك صلاحية الدخول للكاشير")

    def quick_inventory(self):
        if any(role in self.roles for role in ["Admin", "Inventory"]):
            self.inventory_management()
        else:
            messagebox.showwarning("صلاحية", "ليس لديك صلاحية الدخول لجرد المخزون")

    def quick_returns(self):
        if any(role in self.roles for role in ["Admin", "Cashier"]):
            self.returns_management()
        else:
            messagebox.showwarning("صلاحية", "ليس لديك صلاحية الدخول للمرتجعات")

    def quick_barcode_scan(self):
        if hasattr(self, "cashier_search_entry") and self.cashier_search_entry.winfo_exists():
            self.barcode_scanner_quick()

    def quick_print_invoice(self):
        if hasattr(self, "cart_tree") and self.cart_tree.winfo_exists():
            if self.cart_tree.get_children():
                self.print_current_invoice()

    def quick_save_invoice(self):
        if hasattr(self, "cart_tree") and self.cart_tree.winfo_exists():
            if self.cart_tree.get_children():
                self.save_invoice()

    def refresh_data(self):
        try:
            if hasattr(self, "products_tree") and self.products_tree.winfo_exists():
                self.load_products_data()
            elif hasattr(self, "sales_tree") and self.sales_tree.winfo_exists():
                self.load_sales_report()
            elif hasattr(self, "suppliers_tree") and self.suppliers_tree.winfo_exists():
                self.load_suppliers_data()
            elif hasattr(self, "customers_tree") and self.customers_tree.winfo_exists():
                self.load_customers_data()
            elif hasattr(self, "users_tree") and self.users_tree.winfo_exists():
                self.load_users_data()
            elif hasattr(self, "alerts_tree") and self.alerts_tree.winfo_exists():
                self.load_alerts_data()
            elif hasattr(self, "inventory_tree") and self.inventory_tree.winfo_exists():
                self.load_inventory_data()
            elif hasattr(self, "returns_tree") and self.returns_tree.winfo_exists():
                self.load_returns_data()
            elif hasattr(self, "invoices_tree") and self.invoices_tree.winfo_exists():
                self.load_invoices_data()
            elif hasattr(self, "expenses_tree") and self.expenses_tree.winfo_exists():
                self.load_expenses_data()
            elif hasattr(self, "balance_tree") and self.balance_tree.winfo_exists():
                self.load_balance_data()
            elif hasattr(self, "inventory_log_tree") and self.inventory_log_tree.winfo_exists():
                self.load_inventory_logs()

            messagebox.showinfo("تم", "تم تحديث البيانات بنجاح")
        except Exception as e:
            messagebox.showinfo("تم", "تم تحديث البيانات بنجاح")

    def focus_search(self):
        if hasattr(self, "search_entry") and self.search_entry.winfo_exists():
            self.search_entry.focus()
        elif hasattr(self, "cashier_search_entry") and self.cashier_search_entry.winfo_exists():
            self.cashier_search_entry.focus()

    def on_close(self):
        self.root.destroy()
        LoginWindow().run()

    # =========================
    # دالة إنشاء الشريط الجانبي المحسنة (الحل الرئيسي)
    # =========================
    def create_sidebar_and_content(self):
        """إنشاء شريط جانبي مع شريط تمرير يعمل بشكل صحيح"""
        
        # الحاوية الرئيسية
        self.main_container = tk.Frame(self.root, bg=COLORS['content_bg'])
        self.main_container.pack(fill="both", expand=True)

        # ===== الشريط الجانبي =====
        sidebar_container = tk.Frame(self.main_container, bg=COLORS['sidebar_bg'], width=260)
        sidebar_container.pack(side="left", fill="y")
        sidebar_container.pack_propagate(False)

        # عنوان الشريط الجانبي
        header_frame = tk.Frame(sidebar_container, bg=COLORS['sidebar_bg'], height=100)
        header_frame.pack(fill="x", pady=(10, 5))
        header_frame.pack_propagate(False)

        icon_label = tk.Label(
            header_frame,
            text="📱",
            font=("Segoe UI", 32),
            bg=COLORS['sidebar_bg'],
            fg=COLORS['gold']
        )
        icon_label.pack(pady=(5, 0))

        title_label = tk.Label(
            header_frame,
            text="نظام الصيانة",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['sidebar_bg'],
            fg=COLORS['white']
        )
        title_label.pack()

        sub_title = tk.Label(
            header_frame,
            text=f"مرحباً {self.username}",
            font=(FONT_FAMILY, FONT_SIZES['small']),
            bg=COLORS['sidebar_bg'],
            fg=COLORS['text_secondary']
        )
        sub_title.pack()

        separator = tk.Frame(sidebar_container, bg=COLORS['primary'], height=2)
        separator.pack(fill="x", pady=8)

        # ===== إطار الأزرار مع شريط تمرير =====
        buttons_container = tk.Frame(sidebar_container, bg=COLORS['sidebar_bg'])
        buttons_container.pack(fill="both", expand=True)

        # إنشاء Canvas و Scrollbar
        self.sidebar_canvas = tk.Canvas(
            buttons_container,
            bg=COLORS['sidebar_bg'],
            highlightthickness=0
        )
        
        sidebar_scroll = tk.Scrollbar(
            buttons_container,
            orient="vertical",
            command=self.sidebar_canvas.yview,
            bg=COLORS['sidebar_bg'],
            troughcolor=COLORS['sidebar_bg'],
            activebackground=COLORS['primary'],
            width=14  # شريط تمرير أوسع
        )
        
        # ترتيب Canvas وشريط التمرير
        self.sidebar_canvas.pack(side="left", fill="both", expand=True)
        sidebar_scroll.pack(side="right", fill="y")
        
        self.sidebar_canvas.configure(yscrollcommand=sidebar_scroll.set)

        # الإطار الداخلي للأزرار
        self.sidebar_inner = tk.Frame(self.sidebar_canvas, bg=COLORS['sidebar_bg'])
        
        # إضافة الإطار الداخلي إلى Canvas
        self.canvas_window = self.sidebar_canvas.create_window(
            (0, 0), 
            window=self.sidebar_inner, 
            anchor="nw",
            width=250
        )

        # ===== دالة تحديث التمرير =====
        def configure_sidebar_scroll(event):
            """تحديث منطقة التمرير عند تغيير المحتوى"""
            # حساب الحجم الكلي للمحتوى
            bbox = self.sidebar_canvas.bbox("all")
            if bbox:
                # تحديث منطقة التمرير
                self.sidebar_canvas.configure(scrollregion=bbox)
            
            # تحديث عرض الإطار الداخلي
            canvas_width = self.sidebar_canvas.winfo_width()
            if canvas_width > 10:
                self.sidebar_canvas.itemconfig(self.canvas_window, width=canvas_width - 5)

        # ربط الأحداث
        self.sidebar_inner.bind("<Configure>", configure_sidebar_scroll)
        
        # عند تغيير حجم Canvas
        def on_canvas_configure(event):
            canvas_width = event.width
            if canvas_width > 10:
                self.sidebar_canvas.itemconfig(self.canvas_window, width=canvas_width - 5)
            # تحديث التمرير
            configure_sidebar_scroll(event)
        
        self.sidebar_canvas.bind("<Configure>", on_canvas_configure)

        # ===== إضافة الأزرار =====
        # الرئيسية
        self.add_sidebar_button_enhanced("🏠 الرئيسية", self.show_home, COLORS['primary_light'])
        
        # قسم المبيعات
        self.add_section_label("💼 المبيعات")
        
        if any(role in self.roles for role in ["Admin", "Cashier"]):
            self.add_sidebar_button_enhanced("💰 الكاشير", self.cashier_screen, COLORS['primary_light'])
            self.add_sidebar_button_enhanced("🧾 الفواتير", self.manage_invoices, COLORS['primary_light'])
            self.add_sidebar_button_enhanced("🔄 المرتجعات", self.returns_management, COLORS['primary_light'])
            self.add_sidebar_button_enhanced("👥 العملاء", self.manage_customers, COLORS['primary_light'])
            self.add_sidebar_button_enhanced("🎫 العروض", self.discounts_management, COLORS['primary_light'])
        
        # قسم المخزون
        if any(role in self.roles for role in ["Admin", "Inventory"]):
            self.add_section_label("📦 المخزون")
            self.add_sidebar_button_enhanced("📦 المنتجات", self.manage_products, COLORS['success'])
            self.add_sidebar_button_enhanced("🏢 الموردين", self.manage_suppliers, COLORS['success'])
            self.add_sidebar_button_enhanced("📊 جرد المخزون", self.inventory_management, COLORS['success'])
            self.add_sidebar_button_enhanced("⚠️ التنبيهات", self.low_stock_alerts, COLORS['success'])
        
        # قسم التقارير
        if any(role in self.roles for role in ["Admin", "Reports"]):
            self.add_section_label("📊 التقارير")
            self.add_sidebar_button_enhanced("📈 التقارير", self.reports_screen, COLORS['secondary'])
            self.add_sidebar_button_enhanced("💰 الرصيد", self.balance_management, COLORS['secondary'])
            self.add_sidebar_button_enhanced("💸 المصاريف", self.daily_expenses, COLORS['secondary'])
            self.add_sidebar_button_enhanced("📊 التقرير اليومي", self.daily_report, COLORS['secondary'])
        
        # قسم الإدارة
        if "Admin" in self.roles:
            self.add_section_label("⚙️ الإدارة")
            self.add_sidebar_button_enhanced("👥 المستخدمين", self.manage_users, COLORS['danger'])
            self.add_sidebar_button_enhanced("🔔 الإشعارات", self.notifications_screen, COLORS['danger'])
            self.add_sidebar_button_enhanced("⚙️ الإعدادات", self.settings_screen, COLORS['danger'])

        # زر تسجيل الخروج
        spacer = tk.Frame(self.sidebar_inner, bg=COLORS['sidebar_bg'], height=10)
        spacer.pack()

        logout_btn = tk.Button(
            self.sidebar_inner,
            text="🚪 تسجيل الخروج",
            command=self.logout,
            bg=COLORS['danger'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
            relief='flat',
            padx=10,
            pady=12,
            cursor='hand2',
            activebackground=COLORS['danger'],
            activeforeground=COLORS['white'],
            bd=0
        )
        logout_btn.pack(fill="x", padx=15, pady=(5, 15))

        # تحديث التمرير بعد إضافة جميع الأزرار
        self.sidebar_canvas.update_idletasks()
        configure_sidebar_scroll(None)

        # ===== ربط عجلة الماوس =====
        def on_mousewheel(event):
            self.sidebar_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def on_mousewheel_win(event):
            self.sidebar_canvas.yview_scroll(-1*event.delta, "units")
        
        # ربط عجلة الماوس
        if sys.platform == "win32":
            self.sidebar_canvas.bind_all("<MouseWheel>", on_mousewheel_win)
        else:
            self.sidebar_canvas.bind_all("<Button-4>", lambda e: self.sidebar_canvas.yview_scroll(-1, "units"))
            self.sidebar_canvas.bind_all("<Button-5>", lambda e: self.sidebar_canvas.yview_scroll(1, "units"))

        # ===== منطقة المحتوى =====
        content_container = tk.Frame(self.main_container, bg=COLORS['content_bg'])
        content_container.pack(side="right", fill="both", expand=True)

        # Canvas مع تمرير للمحتوى
        self.content_canvas = tk.Canvas(
            content_container,
            bg=COLORS['content_bg'],
            highlightthickness=0
        )
        
        self.content_scrollbar = tk.Scrollbar(
            content_container,
            orient="vertical",
            command=self.content_canvas.yview,
            bg=COLORS['content_bg'],
            troughcolor=COLORS['content_bg']
        )
        
        self.content_canvas.pack(side="left", fill="both", expand=True)
        self.content_scrollbar.pack(side="right", fill="y")
        
        self.content_canvas.configure(yscrollcommand=self.content_scrollbar.set)

        self.content_area = tk.Frame(self.content_canvas, bg=COLORS['content_bg'])
        self.content_canvas_window = self.content_canvas.create_window(
            (0, 0),
            window=self.content_area,
            anchor="nw"
        )

        def configure_content_scroll(event):
            bbox = self.content_canvas.bbox("all")
            if bbox:
                self.content_canvas.configure(scrollregion=bbox)
            
            canvas_width = self.content_canvas.winfo_width()
            if canvas_width > 10:
                self.content_canvas.itemconfig(self.content_canvas_window, width=canvas_width - 5)

        self.content_area.bind("<Configure>", configure_content_scroll)
        
        def on_content_canvas_configure(event):
            canvas_width = event.width
            if canvas_width > 10:
                self.content_canvas.itemconfig(self.content_canvas_window, width=canvas_width - 5)
        
        self.content_canvas.bind("<Configure>", on_content_canvas_configure)

    def add_section_label(self, text):
        """إضافة عنوان قسم في الشريط الجانبي"""
        label = tk.Label(
            self.sidebar_inner,
            text=text,
            font=(FONT_FAMILY, FONT_SIZES['small'], 'bold'),
            bg=COLORS['sidebar_bg'],
            fg=COLORS['gray'],
            anchor="w"
        )
        label.pack(fill="x", padx=20, pady=(10, 5))

    def add_sidebar_button_enhanced(self, text, command, color):
        """إضافة زر محسن في الشريط الجانبي"""
        btn = tk.Button(
            self.sidebar_inner,
            text=text,
            command=command,
            bg=COLORS['sidebar_bg'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['body']),
            relief='flat',
            padx=15,
            pady=8,
            anchor="w",
            cursor='hand2',
            activebackground=COLORS['sidebar_hover'],
            activeforeground=COLORS['white'],
            bd=0,
            highlightthickness=0
        )
        btn.pack(fill="x", padx=10, pady=2)
        
        # تأثير hover
        def on_enter(e):
            btn.config(bg=COLORS['sidebar_hover'])
        def on_leave(e):
            if btn != self.active_button:
                btn.config(bg=COLORS['sidebar_bg'])
        
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        
        self.sidebar_buttons.append(btn)
        return btn

    def clear_content_area(self):
        for widget in self.content_area.winfo_children():
            widget.destroy()

    def check_permission(self, required_role):
        if "Admin" in self.roles or required_role in self.roles:
            return True
        messagebox.showerror("خطأ في الصلاحية", "ليس لديك صلاحية للوصول إلى هذا القسم")
        return False

    def check_daily_reset(self):
        try:
            auto_reset = db_exec(
                "SELECT setting_value FROM settings WHERE setting_key='auto_reset_daily'",
                fetch=True,
            )
            if auto_reset and auto_reset[0][0] == "True":
                today = datetime.now().strftime("%Y-%m-%d")
                session = db_exec(
                    "SELECT id FROM daily_sessions WHERE session_date = ?",
                    (today,),
                    True,
                )
                if not session:
                    db_exec(
                        """
                        INSERT INTO daily_sessions (session_date, start_cash, is_closed)
                        VALUES (?, 0, FALSE)
                    """,
                        (today,),
                    )
        except:
            pass

    def reset_daily_session(self):
        if not self.check_permission("Admin"):
            return

        result = messagebox.askyesno(
            "تأكيد",
            "هل تريد إعادة تعيين الجلسة اليومية؟\nسيتم إغلاق الجلسة الحالية وبدء جلسة جديدة",
        )
        if result:
            try:
                today = datetime.now().strftime("%Y-%m-%d")
                db_exec(
                    "UPDATE daily_sessions SET is_closed = TRUE, closed_by = ? WHERE session_date = ? AND is_closed = FALSE",
                    (self.username, today),
                )
                db_exec(
                    "INSERT INTO daily_sessions (session_date, start_cash, is_closed) VALUES (?, 0, FALSE)",
                    (today,),
                )
                messagebox.showinfo("تم", "تم إعادة تعيين الجلسة اليومية بنجاح")
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

    # =======================
    # الصفحة الرئيسية المحسنة
    # =======================
    def show_home(self):
        self.clear_content_area()
        
        main_frame = tk.Frame(self.content_area, bg=COLORS['content_bg'])
        main_frame.pack(fill="both", expand=True, padx=30, pady=30)
        
        header_frame = tk.Frame(
            main_frame,
            bg=COLORS['white'],
            height=80,
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border']
        )
        header_frame.pack(fill="x", pady=(0, 25))
        header_frame.pack_propagate(False)
        
        welcome_label = tk.Label(
            header_frame,
            text=f"مرحباً بك {self.username} في نظام صيانة الهواتف 📱",
            font=(FONT_FAMILY, FONT_SIZES['h2'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        )
        welcome_label.pack(pady=28)
        
        stats_container = tk.Frame(main_frame, bg=COLORS['content_bg'])
        stats_container.pack(fill="both", expand=True)
        
        try:
            products_count = db_exec("SELECT COUNT(*) FROM products", fetch=True)[0][0]
            suppliers_count = db_exec("SELECT COUNT(*) FROM suppliers", fetch=True)[0][0]
            customers_count = db_exec("SELECT COUNT(*) FROM customers", fetch=True)[0][0]
            today_sales = db_exec(
                "SELECT SUM(final_amount) FROM invoices WHERE DATE(sale_date) = DATE('now')",
                fetch=True,
            )[0][0] or 0
            low_stock_count = db_exec(
                "SELECT COUNT(*) FROM products WHERE quantity <= min_quantity",
                fetch=True,
            )[0][0]
            total_inventory_value = db_exec(
                "SELECT SUM(quantity * buy_price) FROM products", fetch=True
            )[0][0] or 0
            pending_returns = db_exec(
                "SELECT COUNT(*) FROM returns WHERE status='معلق'", fetch=True
            )[0][0]
            today_expenses = db_exec(
                "SELECT SUM(amount) FROM daily_expenses WHERE DATE(expense_date) = DATE('now')",
                fetch=True,
            )[0][0] or 0
            today_profit = db_exec(
                "SELECT SUM(profit) FROM sales WHERE DATE(sale_date) = DATE('now')",
                fetch=True,
            )[0][0] or 0
            balance_profit = db_exec(
                "SELECT SUM(profit) FROM balance_transactions WHERE DATE(transaction_date) = DATE('now')",
                fetch=True,
            )[0][0] or 0
        except:
            products_count = suppliers_count = customers_count = today_sales = low_stock_count = 0
            total_inventory_value = pending_returns = today_expenses = today_profit = balance_profit = 0
        
        stats_data = [
            ("المنتجات", products_count, "📦", COLORS['primary']),
            ("الموردين", suppliers_count, "🏢", COLORS['success']),
            ("العملاء", customers_count, "👥", COLORS['secondary']),
            ("مبيعات اليوم", f"{today_sales:.2f} ج.م", "💰", COLORS['primary']),
            ("أرباح المبيعات", f"{today_profit:.2f} ج.م", "📈", COLORS['success']),
            ("أرباح الرصيد", f"{balance_profit:.2f} ج.م", "📱", COLORS['info']),
            ("مصاريف اليوم", f"{today_expenses:.2f} ج.م", "💸", COLORS['danger']),
            ("صافي الربح", f"{today_profit + balance_profit - today_expenses:.2f} ج.م", "🏆", COLORS['primary']),
            ("تنبيهات المخزون", low_stock_count, "⚠️", COLORS['danger'] if low_stock_count > 0 else COLORS['success']),
            ("قيمة المخزون", f"{total_inventory_value:.2f} ج.م", "💎", COLORS['info']),
            ("مرتجعات معلقة", pending_returns, "🔄", COLORS['secondary'] if pending_returns > 0 else COLORS['gray']),
        ]
        
        for i, (title, value, icon, color) in enumerate(stats_data):
            card = create_card(stats_container, title, value, icon, color)
            row = i // 4
            col = i % 4
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
        
        for i in range(4):
            stats_container.grid_columnconfigure(i, weight=1)
        
        help_frame = tk.Frame(main_frame, bg=COLORS['content_bg'])
        help_frame.pack(pady=20)
        
        help_label = tk.Label(
            help_frame,
            text="🚀 استخدم الشريط الجانبي للتنقل بين الأقسام | F1 للمساعدة",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            fg=COLORS['text_secondary'],
            bg=COLORS['content_bg']
        )
        help_label.pack()

    # =======================
    # الكاشير المحسن
    # =======================
    def cashier_screen(self):
        if not self.check_permission("Cashier"):
            return

        self.clear_content_area()
        self.current_cart = {}

        main_frame = tk.Frame(self.content_area, bg=COLORS['content_bg'])
        main_frame.pack(fill="both", expand=True, padx=15, pady=15)

        header_frame = tk.Frame(
            main_frame,
            bg=COLORS['white'],
            height=60,
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border']
        )
        header_frame.pack(fill="x", pady=(0, 15))
        header_frame.pack_propagate(False)

        tk.Label(
            header_frame,
            text="💰 كاشير مركز صيانة الهواتف - النظام الذكي",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=15)

        search_frame = tk.Frame(
            main_frame,
            bg=COLORS['white'],
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border'],
            padx=15,
            pady=15
        )
        search_frame.pack(fill="x", pady=10)

        tk.Label(
            search_frame,
            text="🔍 بحث سريع (اسم المنتج أو الباركود):",
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(anchor="w")

        search_input_frame = tk.Frame(search_frame, bg=COLORS['white'])
        search_input_frame.pack(fill="x", pady=8)

        self.cashier_search_entry = tk.Entry(
            search_input_frame,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['gray_light'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        self.cashier_search_entry.pack(side="left", fill="x", expand=True, padx=5)
        self.cashier_search_entry.bind("<Return>", lambda e: self.cashier_search_products())
        self.cashier_search_entry.focus()

        tk.Button(
            search_input_frame,
            text="🔍 بحث",
            command=self.cashier_search_products,
            bg=COLORS['primary'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=15,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)

        tk.Button(
            search_input_frame,
            text="📷 مسح باركود",
            command=self.barcode_scanner_quick,
            bg=COLORS['secondary'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=15,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)

        content_frame = tk.Frame(main_frame, bg=COLORS['content_bg'])
        content_frame.pack(fill="both", expand=True, pady=10)

        left_frame = tk.Frame(
            content_frame,
            bg=COLORS['white'],
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border'],
            padx=10,
            pady=10
        )
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

        tk.Label(
            left_frame,
            text="📦 نتائج البحث:",
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(anchor="w")

        search_tree_frame = tk.Frame(left_frame, bg=COLORS['white'])
        search_tree_frame.pack(fill="both", expand=True, pady=5)

        self.cashier_search_tree = create_styled_treeview(
            search_tree_frame,
            columns=("id", "name", "price", "stock", "barcode"),
            headings={"id": "ID", "name": "المنتج", "price": "السعر", "stock": "المخزون", "barcode": "الباركود"},
            height=12,
            column_widths=[60, 150, 80, 80, 100]
        )
        self.cashier_search_tree.pack(side="left", fill="both", expand=True)
        
        scrollbar_search = ttk.Scrollbar(
            search_tree_frame,
            orient="vertical",
            command=self.cashier_search_tree.yview
        )
        self.cashier_search_tree.configure(yscrollcommand=scrollbar_search.set)
        scrollbar_search.pack(side="right", fill="y")

        self.cashier_search_tree.bind("<Double-1>", lambda e: self.quick_add_to_cart())
        self.cashier_search_tree.bind("<Return>", lambda e: self.quick_add_to_cart())

        right_frame = tk.Frame(
            content_frame,
            bg=COLORS['white'],
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border'],
            padx=10,
            pady=10
        )
        right_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))

        tk.Label(
            right_frame,
            text="🛒 سلة المشتريات:",
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(anchor="w")

        cart_tree_frame = tk.Frame(right_frame, bg=COLORS['white'])
        cart_tree_frame.pack(fill="both", expand=True, pady=5)

        self.cart_tree = create_styled_treeview(
            cart_tree_frame,
            columns=("name", "price", "qty", "total"),
            headings={"name": "المنتج", "price": "السعر", "qty": "الكمية", "total": "الإجمالي"},
            height=12,
            column_widths=[150, 80, 80, 100]
        )
        self.cart_tree.pack(side="left", fill="both", expand=True)
        
        scrollbar_cart = ttk.Scrollbar(
            cart_tree_frame,
            orient="vertical",
            command=self.cart_tree.yview
        )
        self.cart_tree.configure(yscrollcommand=scrollbar_cart.set)
        scrollbar_cart.pack(side="right", fill="y")
        self.cart_tree.bind("<Delete>", lambda e: self.remove_from_cart())

        invoice_frame = tk.Frame(
            main_frame,
            bg=COLORS['white'],
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border'],
            padx=15,
            pady=15
        )
        invoice_frame.pack(fill="x", pady=10)

        customer_frame = tk.Frame(invoice_frame, bg=COLORS['white'])
        customer_frame.pack(fill="x", pady=5)

        tk.Label(
            customer_frame,
            text="اسم العميل:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary']
        ).pack(side="left")
        
        self.customer_name_entry = tk.Entry(
            customer_frame,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['gray_light'],
            relief='flat',
            width=25
        )
        self.customer_name_entry.pack(side="left", padx=5)
        self.customer_name_entry.insert(0, "عميل نقدي")

        tk.Label(
            customer_frame,
            text="طريقة الدفع:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary']
        ).pack(side="left", padx=(20, 0))
        
        self.payment_method_var = tk.StringVar(value="نقدي")
        payment_methods = ["نقدي", "بطاقة ائتمان", "تحويل بنكي", "محفظة إلكترونية"]
        payment_combo = ttk.Combobox(
            customer_frame,
            textvariable=self.payment_method_var,
            values=payment_methods,
            state="readonly",
            width=15
        )
        payment_combo.pack(side="left", padx=5)

        totals_frame = tk.Frame(invoice_frame, bg=COLORS['white'])
        totals_frame.pack(fill="x", pady=10)

        self.total_var = tk.DoubleVar(value=0.0)
        self.tax_var = tk.DoubleVar(value=0.0)
        self.discount_var = tk.DoubleVar(value=0.0)
        self.final_total_var = tk.DoubleVar(value=0.0)

        def calculate_totals():
            total = self.total_var.get()
            tax_rate = float(
                db_exec(
                    "SELECT setting_value FROM settings WHERE setting_key='tax_rate'",
                    fetch=True,
                )[0][0]
            )
            tax = total * (tax_rate / 100)
            discount = self.discount_var.get()
            final = total + tax - discount
            self.tax_var.set(tax)
            self.final_total_var.set(final)

        totals_row = tk.Frame(totals_frame, bg=COLORS['white'])
        totals_row.pack()

        tk.Label(
            totals_row,
            text="المجموع:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary']
        ).pack(side="left")
        
        tk.Label(
            totals_row,
            textvariable=self.total_var,
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            fg=COLORS['text_primary'],
            bg=COLORS['white']
        ).pack(side="left", padx=5)

        tk.Label(
            totals_row,
            text="الضريبة:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary']
        ).pack(side="left", padx=(20, 0))
        
        tk.Label(
            totals_row,
            textvariable=self.tax_var,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            fg=COLORS['danger'],
            bg=COLORS['white']
        ).pack(side="left", padx=5)

        tk.Label(
            totals_row,
            text="الخصم:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary']
        ).pack(side="left", padx=(20, 0))
        
        discount_entry = tk.Entry(
            totals_row,
            textvariable=self.discount_var,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            width=8,
            bg=COLORS['gray_light'],
            relief='flat'
        )
        discount_entry.pack(side="left", padx=5)
        discount_entry.bind("<KeyRelease>", lambda e: calculate_totals())

        tk.Label(
            totals_row,
            text="الإجمالي النهائي:",
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(side="left", padx=(20, 0))
        
        tk.Label(
            totals_row,
            textvariable=self.final_total_var,
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            fg=COLORS['success'],
            bg=COLORS['white']
        ).pack(side="left", padx=5)

        controls_frame = tk.Frame(main_frame, bg=COLORS['content_bg'])
        controls_frame.pack(fill="x", pady=10)

        button_style = {
            "font": (FONT_FAMILY, FONT_SIZES['button']),
            "relief": 'flat',
            "padx": 15,
            "pady": 8,
            "cursor": 'hand2'
        }

        tk.Button(
            controls_frame,
            text="🖨️ طباعة (F3)",
            command=self.print_current_invoice,
            bg=COLORS['primary'],
            fg=COLORS['white'],
            **button_style
        ).pack(side="left", padx=5)

        tk.Button(
            controls_frame,
            text="💾 حفظ (F4)",
            command=self.save_invoice,
            bg=COLORS['success'],
            fg=COLORS['white'],
            **button_style
        ).pack(side="left", padx=5)

        tk.Button(
            controls_frame,
            text="📱 QR",
            command=self.generate_qr,
            bg=COLORS['secondary'],
            fg=COLORS['white'],
            **button_style
        ).pack(side="left", padx=5)

        tk.Button(
            controls_frame,
            text="🔄 جديد",
            command=self.cashier_screen,
            bg=COLORS['info'],
            fg=COLORS['white'],
            **button_style
        ).pack(side="left", padx=5)

        tk.Button(
            controls_frame,
            text="🗑️ مسح",
            command=self.clear_cart,
            bg=COLORS['danger'],
            fg=COLORS['white'],
            **button_style
        ).pack(side="left", padx=5)

    def cashier_search_products(self):
        search_term = self.cashier_search_entry.get().strip()
        if not search_term:
            return

        for item in self.cashier_search_tree.get_children():
            self.cashier_search_tree.delete(item)

        products = db_exec(
            """SELECT id, name, sell_price, quantity, barcode 
                            FROM products 
                            WHERE name LIKE ? OR barcode LIKE ?""",
            (f"%{search_term}%", f"%{search_term}%"),
            True,
        )

        for product in products:
            tags = ("low_stock",) if product[3] <= 5 else ()
            self.cashier_search_tree.insert("", "end", values=product, tags=tags)

        self.cashier_search_tree.tag_configure("low_stock", background="#fff3cd")

    def quick_add_to_cart(self):
        selection = self.cashier_search_tree.selection()
        if not selection:
            return

        item = self.cashier_search_tree.item(selection[0])
        product_id, name, price, stock, barcode = item["values"]

        if int(stock) <= 0:
            messagebox.showwarning("تنبيه", f"المنتج {name} غير متوفر في المخزون")
            return

        if product_id in self.current_cart:
            if self.current_cart[product_id]["qty"] >= int(stock):
                messagebox.showwarning("تنبيه", f"الكمية المطلوبة غير متوفرة في المخزون")
                return
            self.current_cart[product_id]["qty"] += 1
        else:
            self.current_cart[product_id] = {
                "name": name,
                "price": float(price),
                "qty": 1,
                "barcode": barcode,
                "stock": int(stock),
            }

        self.update_cart_display()

    def update_cart_display(self):
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)

        total = 0
        for product_id, item in self.current_cart.items():
            item_total = item["price"] * item["qty"]
            total += item_total
            self.cart_tree.insert(
                "",
                "end",
                values=(
                    item["name"],
                    f"{item['price']:.2f}",
                    item["qty"],
                    f"{item_total:.2f}",
                ),
            )

        self.total_var.set(total)
        self.calculate_totals()

    def calculate_totals(self):
        total = self.total_var.get()
        tax_rate = float(
            db_exec(
                "SELECT setting_value FROM settings WHERE setting_key='tax_rate'",
                fetch=True,
            )[0][0]
        )
        tax = total * (tax_rate / 100)
        discount = self.discount_var.get()
        final = total + tax - discount
        self.tax_var.set(tax)
        self.final_total_var.set(final)

    def remove_from_cart(self):
        selection = self.cart_tree.selection()
        if not selection:
            return

        item = self.cart_tree.item(selection[0])
        product_name = item["values"][0]

        for pid, item_data in self.current_cart.items():
            if item_data["name"] == product_name:
                del self.current_cart[pid]
                break

        self.update_cart_display()

    def clear_cart(self):
        self.current_cart = {}
        self.update_cart_display()
        self.discount_var.set(0.0)

    def barcode_scanner_quick(self):
        barcode = simpledialog.askstring("مسح الباركود", "أدخل أو امسح الباركود:")
        if barcode:
            product = db_exec(
                "SELECT id, name, sell_price, quantity, barcode FROM products WHERE barcode=?",
                (barcode,),
                True,
            )
            if product:
                product_id, name, price, stock, barcode = product[0]

                if int(stock) <= 0:
                    messagebox.showwarning("تنبيه", f"المنتج {name} غير متوفر في المخزون")
                    return

                if product_id in self.current_cart:
                    if self.current_cart[product_id]["qty"] >= int(stock):
                        messagebox.showwarning("تنبيه", f"الكمية المطلوبة غير متوفرة في المخزون")
                        return
                    self.current_cart[product_id]["qty"] += 1
                else:
                    self.current_cart[product_id] = {
                        "name": name,
                        "price": float(price),
                        "qty": 1,
                        "barcode": barcode,
                        "stock": int(stock),
                    }

                self.update_cart_display()
                messagebox.showinfo("تم", f"تم إضافة {name} إلى السلة")
            else:
                messagebox.showwarning("غير موجود", "لم يتم العثور على منتج بهذا الباركود")

    def save_invoice(self):
        if not self.current_cart:
            messagebox.showwarning("تحذير", "السلة فارغة")
            return

        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        total_profit = 0
        customer_name = self.customer_name_entry.get().strip() or "عميل نقدي"
        payment_method = self.payment_method_var.get()
        invoice_number = f"INV-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        for product_id, item in self.current_cart.items():
            product_data = db_exec(
                "SELECT quantity FROM products WHERE id=?", (product_id,), True
            )
            if product_data:
                current_stock = product_data[0][0]
                if item["qty"] > current_stock:
                    messagebox.showerror("خطأ", f"المنتج {item['name']} غير متوفر بالكمية المطلوبة")
                    return

        for product_id, item in self.current_cart.items():
            name, price, qty = item["name"], item["price"], item["qty"]
            total = price * qty

            product_data = db_exec(
                "SELECT buy_price FROM products WHERE id=?", (product_id,), True
            )
            if product_data:
                buy_price = product_data[0][0]
                profit = (float(price) - float(buy_price)) * int(qty)
                total_profit += profit

                db_exec(
                    """INSERT INTO sales (product_id, qty, price, total, profit, sale_date, cashier_name, payment_method, invoice_number) 
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        product_id,
                        qty,
                        price,
                        total,
                        profit,
                        current_time,
                        self.username,
                        payment_method,
                        invoice_number,
                    ),
                )

                db_exec(
                    "UPDATE products SET quantity = quantity - ? WHERE id = ?",
                    (qty, product_id),
                )

                current_qty = db_exec(
                    "SELECT quantity FROM products WHERE id=?", (product_id,), True
                )[0][0]
                db_exec(
                    """
                    INSERT INTO inventory_logs (product_id, change_type, old_quantity, new_quantity, change_amount, reason, created_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        product_id,
                        "بيع",
                        current_qty + qty,
                        current_qty,
                        -qty,
                        f"بيع - فاتورة {invoice_number}",
                        self.username,
                    ),
                )

        today = datetime.now().strftime("%Y-%m-%d")
        session = db_exec(
            "SELECT id, total_sales, total_profit FROM daily_sessions WHERE session_date = ? AND is_closed = FALSE",
            (today,),
            True,
        )
        if session:
            new_sales = session[0][1] + self.total_var.get()
            new_profit = session[0][2] + total_profit
            db_exec(
                "UPDATE daily_sessions SET total_sales = ?, total_profit = ? WHERE session_date = ? AND is_closed = FALSE",
                (new_sales, new_profit, today),
            )
        else:
            db_exec(
                "INSERT INTO daily_sessions (session_date, start_cash, total_sales, total_profit, is_closed) VALUES (?, 0, ?, ?, FALSE)",
                (today, self.total_var.get(), total_profit),
            )

        db_exec(
            """
            INSERT INTO invoices (invoice_number, total_amount, tax_amount, discount_amount, final_amount, customer_name, sale_date, cashier_name, payment_method)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                invoice_number,
                self.total_var.get(),
                self.tax_var.get(),
                self.discount_var.get(),
                self.final_total_var.get(),
                customer_name,
                current_time,
                self.username,
                payment_method,
            ),
        )

        for product_id, item in self.current_cart.items():
            db_exec(
                """
                INSERT INTO invoice_items (invoice_number, product_id, product_name, qty, price, total, profit)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    invoice_number,
                    product_id,
                    item["name"],
                    item["qty"],
                    item["price"],
                    item["price"] * item["qty"],
                    (item["price"] - float(db_exec("SELECT buy_price FROM products WHERE id=?", (product_id,), True)[0][0])) * item["qty"],
                ),
            )

        messagebox.showinfo(
            "تم",
            f"تم حفظ الفاتورة بنجاح!\nرقم الفاتورة: {invoice_number}\nالعميل: {customer_name}\nالإجمالي: {self.total_var.get():.2f} ج.م\nالربح: {total_profit:.2f} ج.م",
        )

        self.print_current_invoice(invoice_number)
        self.clear_cart()

    def print_current_invoice(self, invoice_number=None):
        if not self.current_cart:
            messagebox.showwarning("تحذير", "السلة فارغة")
            return

        if not invoice_number:
            invoice_number = f"INV-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        invoice_data = {
            "invoice_number": invoice_number,
            "total_amount": self.total_var.get(),
            "tax_amount": self.tax_var.get(),
            "discount_amount": self.discount_var.get(),
            "final_amount": self.final_total_var.get(),
            "customer_name": self.customer_name_entry.get().strip() or "عميل نقدي",
            "sale_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cashier_name": self.username,
            "payment_method": self.payment_method_var.get(),
            "tax_rate": float(
                db_exec(
                    "SELECT setting_value FROM settings WHERE setting_key='tax_rate'",
                    fetch=True,
                )[0][0]
            ),
        }

        items = []
        for product_id, item in self.current_cart.items():
            items.append(
                {
                    "name": item["name"],
                    "qty": item["qty"],
                    "price": item["price"],
                    "total": item["price"] * item["qty"],
                }
            )

        if print_invoice(invoice_data, items):
            messagebox.showinfo("تم", "تم إرسال الفاتورة للطابعة بنجاح!")
        else:
            messagebox.showwarning("تنبيه", "تم حفظ الفاتورة ولكن حدث خطأ في الطباعة")

    def generate_qr(self):
        if self.final_total_var.get() <= 0:
            messagebox.showwarning("تحذير", "لا يوجد مبلغ لإنشاء QR code")
            return

        customer_name = self.customer_name_entry.get().strip() or "عميل نقدي"
        payment_method = self.payment_method_var.get()

        qr_data = f"""
        فاتورة بيع - نظام صيانة الهواتف
        التاريخ: {datetime.now().strftime("%Y-%m-%d %H:%M")}
        العميل: {customer_name}
        طريقة الدفع: {payment_method}
        الإجمالي: {self.final_total_var.get():.2f} جنيه مصري
        الكاشير: {self.username}
        """

        qr = qrcode.make(qr_data)
        bio = io.BytesIO()
        qr.save(bio, format="PNG")
        bio.seek(0)

        qr_window = tk.Toplevel(self.root)
        qr_window.title("QR Code - الفاتورة")
        qr_window.geometry("300x350")

        img = Image.open(bio)
        img_tk = ImageTk.PhotoImage(img)

        tk.Label(qr_window, image=img_tk).pack(pady=10)
        tk.Label(qr_window, text="QR Code للفاتورة", font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold')).pack()

        qr_window.image = img_tk

    # =======================
    # دوال إدارة المنتجات (محسنة)
    # =======================
    def manage_products(self):
        if not self.check_permission("Inventory"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg=COLORS['content_bg'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        header_frame = tk.Frame(
            frame,
            bg=COLORS['white'],
            height=50,
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border']
        )
        header_frame.pack(fill="x", pady=(0, 15))
        header_frame.pack_propagate(False)

        tk.Label(
            header_frame,
            text="📦 إدارة المنتجات - مستلزمات الهواتف",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=10)

        search_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        search_frame.pack(fill="x", pady=10)

        tk.Label(
            search_frame,
            text="بحث:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['content_bg'],
            fg=COLORS['text_secondary']
        ).pack(side="left")
        
        self.search_entry = tk.Entry(
            search_frame,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            width=30,
            bg=COLORS['white'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        self.search_entry.pack(side="left", padx=5)
        self.search_entry.bind("<Return>", lambda e: self.search_products())

        tk.Button(
            search_frame,
            text="🔍 بحث",
            command=self.search_products,
            bg=COLORS['primary'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)

        actions_frame = tk.Frame(search_frame, bg=COLORS['content_bg'])
        actions_frame.pack(side="right")

        tk.Button(
            actions_frame,
            text="➕ إضافة منتج",
            command=self.add_product_dialog,
            bg=COLORS['success'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=2)

        tk.Button(
            actions_frame,
            text="📷 عرض الباركود",
            command=self.show_product_barcode,
            bg=COLORS['secondary'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=2)

        tk.Button(
            actions_frame,
            text="🔄 تحديث",
            command=self.load_products_data,
            bg=COLORS['info'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=2)

        tree_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        tree_frame.pack(fill="both", expand=True)

        self.products_tree = create_styled_treeview(
            tree_frame,
            columns=("id", "name", "barcode", "buy", "sell", "qty", "min_qty", "category"),
            headings={
                "id": "ID",
                "name": "الاسم",
                "barcode": "الباركود",
                "buy": "سعر الشراء",
                "sell": "سعر البيع",
                "qty": "الكمية",
                "min_qty": "الحد الأدنى",
                "category": "الفئة"
            },
            height=20,
            column_widths=[50, 150, 120, 80, 80, 80, 80, 100]
        )
        self.products_tree.pack(side="left", fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.products_tree.yview
        )
        self.products_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self.load_products_data()

    def load_products_data(self, search_term=None):
        for item in self.products_tree.get_children():
            self.products_tree.delete(item)

        try:
            if search_term:
                products = db_exec(
                    """
                    SELECT id, name, barcode, buy_price, sell_price, quantity, min_quantity, category 
                    FROM products 
                    WHERE name LIKE ? OR barcode LIKE ? OR category LIKE ?
                """,
                    (f"%{search_term}%", f"%{search_term}%", f"%{search_term}%"),
                    True,
                )
            else:
                products = db_exec(
                    """
                    SELECT id, name, barcode, buy_price, sell_price, quantity, min_quantity, category 
                    FROM products
                """,
                    fetch=True,
                )

            for product in products:
                tags = ("low_stock",) if product[5] <= product[6] else ()
                self.products_tree.insert("", "end", values=product, tags=tags)

            self.products_tree.tag_configure("low_stock", background="#ffcccc")
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def search_products(self):
        search_term = self.search_entry.get().strip()
        self.load_products_data(search_term)

    def add_product_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة منتج جديد - مستلزمات الهواتف")
        dialog.geometry("550x700")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        main_frame = tk.Frame(dialog, bg=COLORS['white'])
        main_frame.pack(fill="both", expand=True, padx=30, pady=30)

        tk.Label(
            main_frame,
            text="إضافة منتج جديد",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=(0, 20))

        fields = {}
        field_names = [
            ("الاسم", "text"),
            ("سعر الشراء", "number"),
            ("سعر البيع", "number"),
            ("الكمية", "number"),
            ("الحد الأدنى", "number"),
            ("الفئة", "text"),
            ("الوصف", "text"),
        ]

        for field_name, field_type in field_names:
            frame_row = tk.Frame(main_frame, bg=COLORS['white'])
            frame_row.pack(fill="x", pady=5)
            
            tk.Label(
                frame_row,
                text=f"{field_name}:",
                font=(FONT_FAMILY, FONT_SIZES['body']),
                bg=COLORS['white'],
                fg=COLORS['text_secondary'],
                width=15,
                anchor="e"
            ).pack(side="left")
            
            entry = tk.Entry(
                frame_row,
                font=(FONT_FAMILY, FONT_SIZES['body']),
                bg=COLORS['gray_light'],
                relief='flat',
                highlightthickness=1,
                highlightcolor=COLORS['primary']
            )
            entry.pack(side="left", fill="x", expand=True, padx=(10, 0))
            fields[field_name] = entry
            
            if field_name == "الحد الأدنى":
                entry.insert(0, "5")
            elif field_name == "الفئة":
                entry.insert(0, "مستلزمات هاتف")

        frame_row = tk.Frame(main_frame, bg=COLORS['white'])
        frame_row.pack(fill="x", pady=5)
        
        tk.Label(
            frame_row,
            text="المورد:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary'],
            width=15,
            anchor="e"
        ).pack(side="left")
        
        suppliers = db_exec("SELECT id, name FROM suppliers", fetch=True)
        supplier_var = tk.StringVar()
        supplier_combo = ttk.Combobox(
            frame_row,
            textvariable=supplier_var,
            values=(
                [f"{s[0]} - {s[1]}" for s in suppliers]
                if suppliers
                else ["لا يوجد موردين"]
            ),
            state="readonly",
            font=(FONT_FAMILY, FONT_SIZES['body'])
        )
        supplier_combo.pack(side="left", fill="x", expand=True, padx=(10, 0))

        frame_row = tk.Frame(main_frame, bg=COLORS['white'])
        frame_row.pack(fill="x", pady=5)
        
        tk.Label(
            frame_row,
            text="الباركود:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary'],
            width=15,
            anchor="e"
        ).pack(side="left")
        
        barcode_frame = tk.Frame(frame_row, bg=COLORS['white'])
        barcode_frame.pack(side="left", fill="x", expand=True, padx=(10, 0))
        
        barcode_var = tk.StringVar(value=generate_barcode())
        barcode_entry = tk.Entry(
            barcode_frame,
            textvariable=barcode_var,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['gray_light'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        barcode_entry.pack(side="left", fill="x", expand=True)

        def generate_new_barcode():
            barcode_var.set(generate_barcode())

        tk.Button(
            barcode_frame,
            text="🔄 توليد",
            command=generate_new_barcode,
            bg=COLORS['info'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['small']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="right", padx=(5, 0))

        def save_product():
            try:
                name = fields["الاسم"].get().strip()
                buy_price = float(fields["سعر الشراء"].get())
                sell_price = float(fields["سعر البيع"].get())
                quantity = int(fields["الكمية"].get())
                min_quantity = int(fields["الحد الأدنى"].get())
                category = fields["الفئة"].get().strip()
                description = fields["الوصف"].get().strip()
                barcode_num = barcode_var.get().strip()

                supplier_text = supplier_var.get()
                supplier_id = (
                    int(supplier_text.split(" - ")[0])
                    if supplier_text and " - " in supplier_text
                    else None
                )

                if not name:
                    messagebox.showerror("خطأ", "يرجى إدخال اسم المنتج")
                    return

                if not barcode_num:
                    messagebox.showerror("خطأ", "يرجى إدخال رقم الباركود")
                    return

                existing = db_exec(
                    "SELECT id FROM products WHERE barcode=?", (barcode_num,), True
                )
                if existing:
                    messagebox.showerror("خطأ", "رقم الباركود مستخدم مسبقاً")
                    return

                barcode_image_path = create_simple_barcode(barcode_num, name)

                db_exec(
                    """
                    INSERT INTO products 
                    (name, barcode, buy_price, sell_price, quantity, min_quantity, category, supplier_id, barcode_image, description) 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        name,
                        barcode_num,
                        buy_price,
                        sell_price,
                        quantity,
                        min_quantity,
                        category,
                        supplier_id,
                        barcode_image_path,
                        description,
                    ),
                )

                messagebox.showinfo(
                    "تم", f"تم إضافة المنتج بنجاح!\nالباركود: {barcode_num}"
                )
                self.load_products_data()
                dialog.destroy()

            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال أرقام صحيحة في الحقول المناسبة")
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg=COLORS['white'])
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ المنتج",
            command=save_product,
            bg=COLORS['success'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)
        
        tk.Button(
            btn_frame,
            text="إلغاء",
            command=dialog.destroy,
            bg=COLORS['danger'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)

    def show_product_barcode(self):
        selection = self.products_tree.selection()
        if not selection:
            messagebox.showwarning("تحذير", "يرجى اختيار منتج من الجدول")
            return

        item = self.products_tree.item(selection[0])
        product_id, name, barcode, buy, sell, qty, min_qty, category = item["values"]

        barcode_data = db_exec(
            "SELECT barcode_image FROM products WHERE id=?", (product_id,), True
        )
        if not barcode_data or not barcode_data[0][0]:
            messagebox.showinfo("معلومة", "لا توجد صورة باركود لهذا المنتج")
            return

        barcode_image_path = barcode_data[0][0]

        barcode_window = tk.Toplevel(self.root)
        barcode_window.title(f"باركود المنتج: {name}")
        barcode_window.geometry("400x300")

        try:
            img = Image.open(barcode_image_path)
            img = img.resize((350, 120), Image.Resampling.LANCZOS)
            img_tk = ImageTk.PhotoImage(img)

            tk.Label(
                barcode_window,
                text=f"المنتج: {name}",
                font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold')
            ).pack(pady=10)
            tk.Label(
                barcode_window,
                text=f"الباركود: {barcode}",
                font=(FONT_FAMILY, FONT_SIZES['body'])
            ).pack(pady=5)
            tk.Label(barcode_window, image=img_tk).pack(pady=10)

            barcode_window.image = img_tk

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل صورة الباركود: {str(e)}")

    # =======================
    # إدارة الموردين (محسنة)
    # =======================
    def manage_suppliers(self):
        if not self.check_permission("Inventory"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg=COLORS['content_bg'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        header_frame = tk.Frame(
            frame,
            bg=COLORS['white'],
            height=50,
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border']
        )
        header_frame.pack(fill="x", pady=(0, 15))
        header_frame.pack_propagate(False)

        tk.Label(
            header_frame,
            text="🏢 إدارة الموردين",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=10)

        btn_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        btn_frame.pack(pady=10)

        tk.Button(
            btn_frame,
            text="➕ إضافة مورد",
            command=self.add_supplier_dialog,
            bg=COLORS['success'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=15,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        tree_frame.pack(fill="both", expand=True)

        self.suppliers_tree = create_styled_treeview(
            tree_frame,
            columns=("id", "name", "company", "phone", "email"),
            headings={
                "id": "ID",
                "name": "الاسم",
                "company": "الشركة",
                "phone": "الهاتف",
                "email": "البريد الإلكتروني"
            },
            height=15,
            column_widths=[50, 150, 150, 120, 150]
        )
        self.suppliers_tree.pack(side="left", fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.suppliers_tree.yview
        )
        self.suppliers_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self.load_suppliers_data()

    def load_suppliers_data(self):
        for item in self.suppliers_tree.get_children():
            self.suppliers_tree.delete(item)

        try:
            suppliers = db_exec(
                "SELECT id, name, company, phone, email FROM suppliers", fetch=True
            )
            for supplier in suppliers:
                self.suppliers_tree.insert("", "end", values=supplier)
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def add_supplier_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة مورد جديد")
        dialog.geometry("550x600")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        main_frame = tk.Frame(dialog, bg=COLORS['white'])
        main_frame.pack(fill="both", expand=True, padx=30, pady=30)

        tk.Label(
            main_frame,
            text="إضافة مورد جديد",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=(0, 20))

        fields = {}
        field_names = ["الاسم", "الشركة", "الهاتف", "البريد الإلكتروني", "العنوان", "ملاحظات"]

        for field_name in field_names:
            frame_row = tk.Frame(main_frame, bg=COLORS['white'])
            frame_row.pack(fill="x", pady=5)
            
            tk.Label(
                frame_row,
                text=f"{field_name}:",
                font=(FONT_FAMILY, FONT_SIZES['body']),
                bg=COLORS['white'],
                fg=COLORS['text_secondary'],
                width=15,
                anchor="e"
            ).pack(side="left")
            
            entry = tk.Entry(
                frame_row,
                font=(FONT_FAMILY, FONT_SIZES['body']),
                bg=COLORS['gray_light'],
                relief='flat',
                highlightthickness=1,
                highlightcolor=COLORS['primary']
            )
            entry.pack(side="left", fill="x", expand=True, padx=(10, 0))
            fields[field_name] = entry

        def save_supplier():
            try:
                name = fields["الاسم"].get().strip()
                company = fields["الشركة"].get().strip()
                phone = fields["الهاتف"].get().strip()
                email = fields["البريد الإلكتروني"].get().strip()
                address = fields["العنوان"].get().strip()
                notes = fields["ملاحظات"].get().strip()

                if not name:
                    messagebox.showerror("خطأ", "يرجى إدخال اسم المورد")
                    return

                db_exec(
                    """
                    INSERT INTO suppliers (name, company, phone, email, address, notes) 
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (name, company, phone, email, address, notes),
                )

                messagebox.showinfo("تم", "تم إضافة المورد بنجاح!")
                self.load_suppliers_data()
                dialog.destroy()

            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg=COLORS['white'])
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ المورد",
            command=save_supplier,
            bg=COLORS['success'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)
        
        tk.Button(
            btn_frame,
            text="إلغاء",
            command=dialog.destroy,
            bg=COLORS['danger'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)

    # =======================
    # باقي الدوال (مختصرة للمساحة)
    # =======================
    def manage_customers(self):
        if not self.check_permission("Cashier"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg=COLORS['content_bg'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        header_frame = tk.Frame(
            frame,
            bg=COLORS['white'],
            height=50,
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border']
        )
        header_frame.pack(fill="x", pady=(0, 15))
        header_frame.pack_propagate(False)

        tk.Label(
            header_frame,
            text="👥 إدارة العملاء",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=10)

        btn_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        btn_frame.pack(pady=10)

        tk.Button(
            btn_frame,
            text="➕ إضافة عميل",
            command=self.add_customer_dialog,
            bg=COLORS['success'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=15,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        tree_frame.pack(fill="both", expand=True)

        self.customers_tree = create_styled_treeview(
            tree_frame,
            columns=("id", "name", "phone", "email", "address", "gmail"),
            headings={
                "id": "ID",
                "name": "الاسم",
                "phone": "الهاتف",
                "email": "البريد الإلكتروني",
                "address": "العنوان",
                "gmail": "Gmail"
            },
            height=15,
            column_widths=[50, 150, 120, 150, 150, 120]
        )
        self.customers_tree.pack(side="left", fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.customers_tree.yview
        )
        self.customers_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self.load_customers_data()

    def load_customers_data(self):
        for item in self.customers_tree.get_children():
            self.customers_tree.delete(item)

        try:
            customers = db_exec(
                "SELECT id, name, phone, email, address, gmail FROM customers",
                fetch=True,
            )
            for customer in customers:
                self.customers_tree.insert("", "end", values=customer)
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def add_customer_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة عميل جديد")
        dialog.geometry("550x550")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        main_frame = tk.Frame(dialog, bg=COLORS['white'])
        main_frame.pack(fill="both", expand=True, padx=30, pady=30)

        tk.Label(
            main_frame,
            text="إضافة عميل جديد",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=(0, 20))

        fields = {}
        field_names = ["الاسم", "الهاتف", "البريد الإلكتروني", "العنوان", "Gmail"]

        for field_name in field_names:
            frame_row = tk.Frame(main_frame, bg=COLORS['white'])
            frame_row.pack(fill="x", pady=5)
            
            tk.Label(
                frame_row,
                text=f"{field_name}:",
                font=(FONT_FAMILY, FONT_SIZES['body']),
                bg=COLORS['white'],
                fg=COLORS['text_secondary'],
                width=15,
                anchor="e"
            ).pack(side="left")
            
            entry = tk.Entry(
                frame_row,
                font=(FONT_FAMILY, FONT_SIZES['body']),
                bg=COLORS['gray_light'],
                relief='flat',
                highlightthickness=1,
                highlightcolor=COLORS['primary']
            )
            entry.pack(side="left", fill="x", expand=True, padx=(10, 0))
            fields[field_name] = entry

        def save_customer():
            try:
                name = fields["الاسم"].get().strip()
                phone = fields["الهاتف"].get().strip()
                email = fields["البريد الإلكتروني"].get().strip()
                address = fields["العنوان"].get().strip()
                gmail = fields["Gmail"].get().strip()

                if not name:
                    messagebox.showerror("خطأ", "يرجى إدخال اسم العميل")
                    return

                db_exec(
                    """
                    INSERT INTO customers (name, phone, email, address, gmail) 
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (name, phone, email, address, gmail),
                )

                messagebox.showinfo("تم", "تم إضافة العميل بنجاح!")
                self.load_customers_data()
                dialog.destroy()

            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg=COLORS['white'])
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ العميل",
            command=save_customer,
            bg=COLORS['success'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)
        
        tk.Button(
            btn_frame,
            text="إلغاء",
            command=dialog.destroy,
            bg=COLORS['danger'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)

    def manage_invoices(self):
        if not self.check_permission("Cashier"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg=COLORS['content_bg'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        header_frame = tk.Frame(
            frame,
            bg=COLORS['white'],
            height=50,
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border']
        )
        header_frame.pack(fill="x", pady=(0, 15))
        header_frame.pack_propagate(False)

        tk.Label(
            header_frame,
            text="🧾 إدارة الفواتير",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=10)

        filter_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        filter_frame.pack(fill="x", pady=10)

        tk.Label(
            filter_frame,
            text="من تاريخ:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['content_bg'],
            fg=COLORS['text_secondary']
        ).pack(side="left")
        
        self.invoice_start_date = tk.Entry(
            filter_frame,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            width=12,
            bg=COLORS['white'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        self.invoice_start_date.pack(side="left", padx=5)
        self.invoice_start_date.insert(0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))

        tk.Label(
            filter_frame,
            text="إلى تاريخ:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['content_bg'],
            fg=COLORS['text_secondary']
        ).pack(side="left", padx=(10, 0))
        
        self.invoice_end_date = tk.Entry(
            filter_frame,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            width=12,
            bg=COLORS['white'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        self.invoice_end_date.pack(side="left", padx=5)
        self.invoice_end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Button(
            filter_frame,
            text="🔍 تطبيق",
            command=self.load_invoices_data,
            bg=COLORS['primary'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)

        tk.Button(
            filter_frame,
            text="🔄 عرض الكل",
            command=lambda: self.load_invoices_data(),
            bg=COLORS['info'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)

        tk.Button(
            filter_frame,
            text="📊 إحصائيات",
            command=self.show_invoice_stats,
            bg=COLORS['secondary'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)

        search_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        search_frame.pack(fill="x", pady=5)

        tk.Label(
            search_frame,
            text="بحث:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['content_bg'],
            fg=COLORS['text_secondary']
        ).pack(side="left")
        
        self.invoice_search_entry = tk.Entry(
            search_frame,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            width=30,
            bg=COLORS['white'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        self.invoice_search_entry.pack(side="left", padx=5)
        self.invoice_search_entry.bind("<Return>", lambda e: self.search_invoices())

        tk.Button(
            search_frame,
            text="🔍 بحث",
            command=self.search_invoices,
            bg=COLORS['primary'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        tree_frame.pack(fill="both", expand=True)

        self.invoices_tree = create_styled_treeview(
            tree_frame,
            columns=("id", "invoice_number", "customer_name", "total", "payment", "date", "cashier"),
            headings={
                "id": "ID",
                "invoice_number": "رقم الفاتورة",
                "customer_name": "اسم العميل",
                "total": "المجموع",
                "payment": "طريقة الدفع",
                "date": "التاريخ",
                "cashier": "الكاشير"
            },
            height=20,
            column_widths=[50, 150, 150, 100, 120, 150, 120]
        )
        self.invoices_tree.pack(side="left", fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.invoices_tree.yview
        )
        self.invoices_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self.load_invoices_data()

    def load_invoices_data(self, search_term=None):
        for item in self.invoices_tree.get_children():
            self.invoices_tree.delete(item)

        try:
            if search_term:
                invoices = db_exec(
                    """
                    SELECT id, invoice_number, customer_name, final_amount, payment_method, sale_date, cashier_name
                    FROM invoices 
                    WHERE invoice_number LIKE ? OR customer_name LIKE ? OR cashier_name LIKE ?
                    ORDER BY sale_date DESC
                """,
                    (f"%{search_term}%", f"%{search_term}%", f"%{search_term}%"),
                    True,
                )
            else:
                start_date = self.invoice_start_date.get().strip()
                end_date = self.invoice_end_date.get().strip()

                if start_date and end_date:
                    invoices = db_exec(
                        """
                        SELECT id, invoice_number, customer_name, final_amount, payment_method, sale_date, cashier_name
                        FROM invoices
                        WHERE DATE(sale_date) BETWEEN ? AND ?
                        ORDER BY sale_date DESC
                    """,
                        (start_date, end_date),
                        True,
                    )
                else:
                    invoices = db_exec(
                        """
                        SELECT id, invoice_number, customer_name, final_amount, payment_method, sale_date, cashier_name
                        FROM invoices
                        ORDER BY sale_date DESC
                    """,
                        fetch=True,
                    )

            for invoice in invoices:
                self.invoices_tree.insert("", "end", values=invoice)
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def search_invoices(self):
        search_term = self.invoice_search_entry.get().strip()
        self.load_invoices_data(search_term)

    def show_invoice_stats(self):
        try:
            start_date = self.invoice_start_date.get().strip()
            end_date = self.invoice_end_date.get().strip()

            if not start_date or not end_date:
                messagebox.showwarning("تحذير", "يرجى تحديد نطاق التاريخ")
                return

            stats = db_exec(
                """
                SELECT 
                    COUNT(*) as count,
                    SUM(final_amount) as total,
                    AVG(final_amount) as average,
                    MIN(final_amount) as min,
                    MAX(final_amount) as max
                FROM invoices
                WHERE DATE(sale_date) BETWEEN ? AND ?
            """,
                (start_date, end_date),
                True,
            )

            if stats and stats[0][0] > 0:
                count, total, average, min_val, max_val = stats[0]
                report = f"""
                📊 إحصائيات الفواتير
                ======================
                الفترة: {start_date} إلى {end_date}
                
                • عدد الفواتير: {count}
                • إجمالي المبيعات: {total:.2f} ج.م
                • متوسط قيمة الفاتورة: {average:.2f} ج.م
                • أقل فاتورة: {min_val:.2f} ج.م
                • أكبر فاتورة: {max_val:.2f} ج.م
                """
                messagebox.showinfo("إحصائيات الفواتير", report)
            else:
                messagebox.showinfo("معلومة", "لا توجد فواتير في هذه الفترة")

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر حساب الإحصائيات: {str(e)}")

    def inventory_management(self):
        if not self.check_permission("Inventory"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg=COLORS['content_bg'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        header_frame = tk.Frame(
            frame,
            bg=COLORS['white'],
            height=50,
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border']
        )
        header_frame.pack(fill="x", pady=(0, 15))
        header_frame.pack_propagate(False)

        tk.Label(
            header_frame,
            text="📊 جرد المخزون",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=10)

        filter_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        filter_frame.pack(fill="x", pady=10)

        tk.Label(
            filter_frame,
            text="من تاريخ:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['content_bg'],
            fg=COLORS['text_secondary']
        ).pack(side="left")
        
        self.inv_start_date = tk.Entry(
            filter_frame,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            width=12,
            bg=COLORS['white'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        self.inv_start_date.pack(side="left", padx=5)
        self.inv_start_date.insert(0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))

        tk.Label(
            filter_frame,
            text="إلى تاريخ:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['content_bg'],
            fg=COLORS['text_secondary']
        ).pack(side="left", padx=(10, 0))
        
        self.inv_end_date = tk.Entry(
            filter_frame,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            width=12,
            bg=COLORS['white'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        self.inv_end_date.pack(side="left", padx=5)
        self.inv_end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Button(
            filter_frame,
            text="🔍 تطبيق",
            command=self.load_inventory_logs,
            bg=COLORS['primary'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)

        actions_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        actions_frame.pack(fill="x", pady=10)

        tk.Button(
            actions_frame,
            text="🔄 تحديث المخزون",
            command=self.update_inventory_dialog,
            bg=COLORS['success'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)

        tk.Button(
            actions_frame,
            text="📈 تقرير الجرد",
            command=self.generate_inventory_report,
            bg=COLORS['primary'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)

        tk.Button(
            actions_frame,
            text="🔄 تحديث البيانات",
            command=self.load_inventory_data,
            bg=COLORS['info'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button']),
            relief='flat',
            padx=10,
            pady=5,
            cursor='hand2'
        ).pack(side="left", padx=5)

        tk.Label(
            frame,
            text="المخزون الحالي:",
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            bg=COLORS['content_bg'],
            fg=COLORS['text_primary']
        ).pack(anchor="w", pady=(10, 5))

        tree_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        tree_frame.pack(fill="both", expand=True)

        self.inventory_tree = create_styled_treeview(
            tree_frame,
            columns=("id", "name", "barcode", "current_qty", "min_qty", "category", "status", "value"),
            headings={
                "id": "ID",
                "name": "الاسم",
                "barcode": "الباركود",
                "current_qty": "الكمية الحالية",
                "min_qty": "الحد الأدنى",
                "category": "الفئة",
                "status": "الحالة",
                "value": "القيمة"
            },
            height=12,
            column_widths=[50, 150, 120, 80, 80, 100, 80, 100]
        )
        self.inventory_tree.pack(side="left", fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.inventory_tree.yview
        )
        self.inventory_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self.load_inventory_data()

        tk.Label(
            frame,
            text="سجل حركة المخزون:",
            font=(FONT_FAMILY, FONT_SIZES['body'], 'bold'),
            bg=COLORS['content_bg'],
            fg=COLORS['text_primary']
        ).pack(anchor="w", pady=(10, 5))

        log_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        log_frame.pack(fill="both", expand=True)

        self.inventory_log_tree = create_styled_treeview(
            log_frame,
            columns=("id", "product", "type", "old_qty", "new_qty", "change", "reason", "date", "by"),
            headings={
                "id": "ID",
                "product": "المنتج",
                "type": "النوع",
                "old_qty": "الكمية القديمة",
                "new_qty": "الكمية الجديدة",
                "change": "التغيير",
                "reason": "السبب",
                "date": "التاريخ",
                "by": "بواسطة"
            },
            height=8,
            column_widths=[50, 120, 80, 80, 80, 80, 120, 150, 100]
        )
        self.inventory_log_tree.pack(side="left", fill="both", expand=True)
        
        log_scrollbar = ttk.Scrollbar(
            log_frame,
            orient="vertical",
            command=self.inventory_log_tree.yview
        )
        self.inventory_log_tree.configure(yscrollcommand=log_scrollbar.set)
        log_scrollbar.pack(side="right", fill="y")

        self.load_inventory_logs()

    def load_inventory_data(self):
        for item in self.inventory_tree.get_children():
            self.inventory_tree.delete(item)

        try:
            products = db_exec(
                """
                SELECT p.id, p.name, p.barcode, p.quantity, p.min_quantity, p.category, p.buy_price
                FROM products p
            """,
                fetch=True,
            )

            for product in products:
                (
                    product_id,
                    name,
                    barcode,
                    quantity,
                    min_quantity,
                    category,
                    buy_price,
                ) = product

                if quantity == 0:
                    status = "⛔ منتهي"
                    tags = ("out_of_stock",)
                elif quantity <= min_quantity:
                    status = "⚠️ منخفض"
                    tags = ("low_stock",)
                else:
                    status = "✅ جيد"
                    tags = ()

                total_value = quantity * buy_price

                self.inventory_tree.insert(
                    "",
                    "end",
                    values=(
                        product_id,
                        name,
                        barcode,
                        quantity,
                        min_quantity,
                        category,
                        status,
                        f"{total_value:.2f}",
                    ),
                    tags=tags,
                )

            self.inventory_tree.tag_configure("out_of_stock", background="#ffcccc")
            self.inventory_tree.tag_configure("low_stock", background="#fff3cd")

            self.check_low_stock_alerts()

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def check_low_stock_alerts(self):
        try:
            products = db_exec(
                "SELECT id, name, quantity, min_quantity FROM products WHERE quantity <= min_quantity",
                fetch=True,
            )

            for product in products:
                product_id, name, quantity, min_quantity = product
                alert_message = f"المنتج {name} منخفض المخزون (الكمية: {quantity}, الحد الأدنى: {min_quantity})"

                existing = db_exec(
                    "SELECT id FROM alerts WHERE product_id = ? AND resolved = FALSE",
                    (product_id,),
                    True,
                )

                if not existing:
                    db_exec(
                        """
                        INSERT INTO alerts (product_id, alert_type, message)
                        VALUES (?, ?, ?)
                    """,
                        (product_id, "مخزون منخفض", alert_message),
                    )

        except Exception as e:
            print(f"خطأ في التحقق من التنبيهات: {e}")

    def load_inventory_logs(self):
        for item in self.inventory_log_tree.get_children():
            self.inventory_log_tree.delete(item)

        try:
            start_date = self.inv_start_date.get().strip()
            end_date = self.inv_end_date.get().strip()

            logs = db_exec(
                """
                SELECT l.id, p.name, l.change_type, l.old_quantity, l.new_quantity, 
                       l.change_amount, l.reason, l.created_date, l.created_by
                FROM inventory_logs l
                JOIN products p ON l.product_id = p.id
                WHERE DATE(l.created_date) BETWEEN ? AND ?
                ORDER BY l.created_date DESC
                LIMIT 50
            """,
                (start_date, end_date),
                True,
            )

            for log in logs:
                self.inventory_log_tree.insert("", "end", values=log)

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل السجل: {str(e)}")

    def update_inventory_dialog(self):
        selection = self.inventory_tree.selection()
        if not selection:
            messagebox.showwarning("تحذير", "يرجى اختيار منتج من الجدول")
            return

        item = self.inventory_tree.item(selection[0])
        product_id, name, barcode, current_qty, min_qty, category, status, value = item["values"]

        dialog = tk.Toplevel(self.root)
        dialog.title("تحديث المخزون")
        dialog.geometry("450x400")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        main_frame = tk.Frame(dialog, bg=COLORS['white'])
        main_frame.pack(fill="both", expand=True, padx=30, pady=30)

        tk.Label(
            main_frame,
            text=f"تحديث مخزون: {name}",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=(0, 15))
        
        tk.Label(
            main_frame,
            text=f"الكمية الحالية: {current_qty}",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary']
        ).pack(pady=5)

        frame_row = tk.Frame(main_frame, bg=COLORS['white'])
        frame_row.pack(fill="x", pady=5)
        
        tk.Label(
            frame_row,
            text="نوع التحديث:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary'],
            width=15,
            anchor="e"
        ).pack(side="left")
        
        update_type_var = tk.StringVar(value="إضافة")
        update_types = ["إضافة", "خصم", "تعديل"]
        update_combo = ttk.Combobox(
            frame_row,
            textvariable=update_type_var,
            values=update_types,
            state="readonly",
            font=(FONT_FAMILY, FONT_SIZES['body'])
        )
        update_combo.pack(side="left", fill="x", expand=True, padx=(10, 0))

        frame_row = tk.Frame(main_frame, bg=COLORS['white'])
        frame_row.pack(fill="x", pady=5)
        
        tk.Label(
            frame_row,
            text="الكمية:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary'],
            width=15,
            anchor="e"
        ).pack(side="left")
        
        quantity_entry = tk.Entry(
            frame_row,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['gray_light'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        quantity_entry.pack(side="left", fill="x", expand=True, padx=(10, 0))

        frame_row = tk.Frame(main_frame, bg=COLORS['white'])
        frame_row.pack(fill="x", pady=5)
        
        tk.Label(
            frame_row,
            text="السبب:",
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['white'],
            fg=COLORS['text_secondary'],
            width=15,
            anchor="e"
        ).pack(side="left")
        
        reason_entry = tk.Entry(
            frame_row,
            font=(FONT_FAMILY, FONT_SIZES['body']),
            bg=COLORS['gray_light'],
            relief='flat',
            highlightthickness=1,
            highlightcolor=COLORS['primary']
        )
        reason_entry.pack(side="left", fill="x", expand=True, padx=(10, 0))
        reason_entry.insert(0, "تحديد يدوي")

        def save_inventory_update():
            try:
                update_type = update_type_var.get()
                quantity_change = int(quantity_entry.get())
                reason = reason_entry.get().strip()

                if not reason:
                    messagebox.showerror("خطأ", "يرجى إدخال سبب التحديث")
                    return

                old_quantity = int(current_qty)

                if update_type == "إضافة":
                    new_quantity = old_quantity + quantity_change
                elif update_type == "خصم":
                    if quantity_change > old_quantity:
                        messagebox.showerror(
                            "خطأ", "الكمية المطلوبة للخصم أكبر من المخزون"
                        )
                        return
                    new_quantity = old_quantity - quantity_change
                else:
                    new_quantity = quantity_change
                    quantity_change = new_quantity - old_quantity

                db_exec(
                    "UPDATE products SET quantity = ? WHERE id = ?",
                    (new_quantity, product_id),
                )

                db_exec(
                    """
                    INSERT INTO inventory_logs (product_id, change_type, old_quantity, new_quantity, change_amount, reason, created_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        product_id,
                        update_type,
                        old_quantity,
                        new_quantity,
                        quantity_change,
                        reason,
                        self.username,
                    ),
                )

                if new_quantity > int(min_qty):
                    db_exec(
                        "UPDATE alerts SET resolved = TRUE WHERE product_id = ? AND alert_type = 'مخزون منخفض' AND resolved = FALSE",
                        (product_id,),
                    )

                messagebox.showinfo(
                    "تم", f"تم تحديث المخزون بنجاح!\nالكمية الجديدة: {new_quantity}"
                )
                self.load_inventory_data()
                self.load_inventory_logs()
                dialog.destroy()

            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال رقم صحيح في حقل الكمية")
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg=COLORS['white'])
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ التحديث",
            command=save_inventory_update,
            bg=COLORS['success'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)
        
        tk.Button(
            btn_frame,
            text="إلغاء",
            command=dialog.destroy,
            bg=COLORS['danger'],
            fg=COLORS['white'],
            font=(FONT_FAMILY, FONT_SIZES['button'], 'bold'),
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2'
        ).pack(side="left", padx=5)

    def generate_inventory_report(self):
        try:
            total_products = db_exec("SELECT COUNT(*) FROM products", fetch=True)[0][0]
            out_of_stock = db_exec(
                "SELECT COUNT(*) FROM products WHERE quantity = 0", fetch=True
            )[0][0]
            low_stock = db_exec(
                "SELECT COUNT(*) FROM products WHERE quantity > 0 AND quantity <= min_quantity",
                fetch=True,
            )[0][0]
            total_value = (
                db_exec("SELECT SUM(quantity * buy_price) FROM products", fetch=True)[
                    0
                ][0]
                or 0
            )
            total_items = (
                db_exec("SELECT SUM(quantity) FROM products", fetch=True)[0][0] or 0
            )

            report = f"""
            📊 تقرير جرد المخزون الشامل
            =============================
            التاريخ: {datetime.now().strftime("%Y-%m-%d %H:%M")}
            
            📈 الإحصائيات:
            • إجمالي المنتجات: {total_products}
            • المنتجات المنتهية: {out_of_stock}
            • المنتجات منخفضة المخزون: {low_stock}
            • إجمالي القطع: {total_items}
            • القيمة الإجمالية للمخزون: {total_value:.2f} ج.م
            
            🏷️ حالة المخزون:
            """

            out_of_stock_products = db_exec(
                """
                SELECT name, quantity, min_quantity 
                FROM products 
                WHERE quantity = 0
            """,
                fetch=True,
            )

            if out_of_stock_products:
                report += "\n⛔ المنتجات المنتهية:\n"
                for product in out_of_stock_products:
                    report += f"   - {product[0]} (المتاح: {product[1]}, الحد الأدنى: {product[2]})\n"

            low_stock_products = db_exec(
                """
                SELECT name, quantity, min_quantity 
                FROM products 
                WHERE quantity > 0 AND quantity <= min_quantity
            """,
                fetch=True,
            )

            if low_stock_products:
                report += "\n⚠️ المنتجات منخفضة المخزون:\n"
                for product in low_stock_products:
                    report += f"   - {product[0]} (المتاح: {product[1]}, الحد الأدنى: {product[2]})\n"

            top_products = db_exec(
                """
                SELECT name, quantity, buy_price, (quantity * buy_price) as total_value
                FROM products 
                ORDER BY total_value DESC 
                LIMIT 5
            """,
                fetch=True,
            )

            if top_products:
                report += "\n🏆 أعلى 5 منتجات قيمة:\n"
                for i, product in enumerate(top_products, 1):
                    report += f"   {i}. {product[0]} - {product[1]} قطعة - {product[3]:.2f} ج.م\n"

            messagebox.showinfo("تقرير جرد المخزون", report)

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر إنشاء التقرير: {str(e)}")

    def inventory_reports(self):
        self.inventory_management()

    def low_stock_alerts(self):
        if not self.check_permission("Inventory"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg=COLORS['content_bg'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        header_frame = tk.Frame(
            frame,
            bg=COLORS['white'],
            height=50,
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border']
        )
        header_frame.pack(fill="x", pady=(0, 15))
        header_frame.pack_propagate(False)

        tk.Label(
            header_frame,
            text="⚠️ تنبيهات المخزون المنخفض",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=10)

        tree_frame = tk.Frame(frame, bg=COLORS['content_bg'])
        tree_frame.pack(fill="both", expand=True)

        self.alerts_tree = create_styled_treeview(
            tree_frame,
            columns=("id", "name", "current_qty", "min_qty", "status"),
            headings={
                "id": "ID",
                "name": "المنتج",
                "current_qty": "الكمية الحالية",
                "min_qty": "الحد الأدنى",
                "status": "الحالة"
            },
            height=15,
            column_widths=[50, 200, 100, 100, 100]
        )
        self.alerts_tree.pack(side="left", fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.alerts_tree.yview
        )
        self.alerts_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        self.load_alerts_data()

    def load_alerts_data(self):
        for item in self.alerts_tree.get_children():
            self.alerts_tree.delete(item)

        try:
            products = db_exec(
                """
                SELECT id, name, quantity, min_quantity 
                FROM products 
                WHERE quantity <= min_quantity
            """,
                fetch=True,
            )

            for product in products:
                status = "⛔ منتهي" if product[2] == 0 else "⚠️ منخفض"
                tags = ("critical",) if product[2] == 0 else ("warning",)
                self.alerts_tree.insert("", "end", values=(*product, status), tags=tags)

            self.alerts_tree.tag_configure("critical", background="#ffcccc")
            self.alerts_tree.tag_configure("warning", background="#fff3cd")
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def returns_management(self):
        if not self.check_permission("Cashier"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg=COLORS['content_bg'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        header_frame = tk.Frame(
            frame,
            bg=COLORS['white'],
            height=50,
            relief='flat',
            bd=0,
            highlightthickness=1,
            highlightcolor=COLORS['border']
        )
        header_frame.pack(fill="x", pady=(0, 15))
        header_frame.pack_propagate(False)

        tk.Label(
            header_frame,
            text="🔄 إدارة المرتجعات",
            font=(FONT_FAMILY, FONT_SIZES['h3'], 'bold'),
            bg=COLORS['white'],
            fg=COLORS['text_primary']
        ).pack(pady=10)
        
        
        filter_frame = tk.Frame(frame, bg="#f0f2f5")
        filter_frame.pack(fill="x", pady=10)

        tk.Label(filter_frame, text="من تاريخ:", bg="#f0f2f5").pack(side="left")
        self.return_start_date = tk.Entry(
            filter_frame, font=("Arial", 10), width=12, relief="solid", bd=1
        )
        self.return_start_date.pack(side="left", padx=5)
        self.return_start_date.insert(
            0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        )

        tk.Label(filter_frame, text="إلى تاريخ:", bg="#f0f2f5").pack(
            side="left", padx=(10, 0)
        )
        self.return_end_date = tk.Entry(
            filter_frame, font=("Arial", 10), width=12, relief="solid", bd=1
        )
        self.return_end_date.pack(side="left", padx=5)
        self.return_end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Button(
            filter_frame,
            text="🔍 تطبيق",
            command=self.load_returns_data,
            bg="#4fc3f7",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tk.Label(filter_frame, text="بحث عن منتج:", bg="#f0f2f5").pack(
            side="left", padx=(20, 0)
        )
        self.return_search_entry = tk.Entry(
            filter_frame, font=("Arial", 10), width=20, relief="solid", bd=1
        )
        self.return_search_entry.pack(side="left", padx=5)
        self.return_search_entry.bind(
            "<Return>", lambda e: self.search_returns_by_product()
        )

        tk.Button(
            filter_frame,
            text="🔍 بحث",
            command=self.search_returns_by_product,
            bg="#4fc3f7",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        actions_frame = tk.Frame(frame, bg="#f0f2f5")
        actions_frame.pack(fill="x", pady=10)

        tk.Button(
            actions_frame,
            text="➕ إضافة مرتجع",
            command=self.add_return_dialog,
            bg="#81c784",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tk.Button(
            actions_frame,
            text="📦 إرجاع بالباركود",
            command=self.return_by_barcode,
            bg="#4fc3f7",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tk.Button(
            actions_frame,
            text="✅ معالجة المرتجع",
            command=self.process_return,
            bg="#ffb74d",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tk.Button(
            actions_frame,
            text="📊 تقرير",
            command=self.generate_returns_report,
            bg="#ce93d8",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg="#f0f2f5")
        tree_frame.pack(fill="both", expand=True)

        self.returns_tree = ttk.Treeview(
            tree_frame,
            columns=(
                "id",
                "invoice",
                "product",
                "qty",
                "price",
                "total",
                "reason",
                "date",
                "status",
                "processed_by",
            ),
            show="headings",
            height=20,
        )

        headers = {
            "id": "ID",
            "invoice": "رقم الفاتورة",
            "product": "المنتج",
            "qty": "الكمية",
            "price": "السعر",
            "total": "الإجمالي",
            "reason": "السبب",
            "date": "التاريخ",
            "status": "الحالة",
            "processed_by": "المعالج",
        }

        for col, text in headers.items():
            self.returns_tree.heading(col, text=text)
            self.returns_tree.column(col, width=90)

        scrollbar = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.returns_tree.yview
        )
        self.returns_tree.configure(yscrollcommand=scrollbar.set)

        self.returns_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.load_returns_data()

    def load_returns_data(self):
        for item in self.returns_tree.get_children():
            self.returns_tree.delete(item)

        try:
            start_date = self.return_start_date.get().strip()
            end_date = self.return_end_date.get().strip()

            returns = db_exec(
                """
                SELECT r.id, r.invoice_number, p.name, r.qty, r.price, r.total, 
                       r.reason, r.return_date, r.status, r.processed_by
                FROM returns r
                JOIN products p ON r.product_id = p.id
                WHERE DATE(r.return_date) BETWEEN ? AND ?
                ORDER BY r.return_date DESC
            """,
                (start_date, end_date),
                True,
            )

            for return_item in returns:
                tags = ("pending",) if return_item[8] == "معلق" else ("processed",)
                self.returns_tree.insert("", "end", values=return_item, tags=tags)

            self.returns_tree.tag_configure("pending", background="#fff3cd")
            self.returns_tree.tag_configure("processed", background="#d4edda")

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def search_returns_by_product(self):
        product_name = self.return_search_entry.get().strip()
        if not product_name:
            self.load_returns_data()
            return

        for item in self.returns_tree.get_children():
            self.returns_tree.delete(item)

        try:
            start_date = self.return_start_date.get().strip()
            end_date = self.return_end_date.get().strip()

            returns = db_exec(
                """
                SELECT r.id, r.invoice_number, p.name, r.qty, r.price, r.total, 
                       r.reason, r.return_date, r.status, r.processed_by
                FROM returns r
                JOIN products p ON r.product_id = p.id
                WHERE p.name LIKE ? AND DATE(r.return_date) BETWEEN ? AND ?
                ORDER BY r.return_date DESC
            """,
                (f"%{product_name}%", start_date, end_date),
                True,
            )

            for return_item in returns:
                tags = ("pending",) if return_item[8] == "معلق" else ("processed",)
                self.returns_tree.insert("", "end", values=return_item, tags=tags)

            self.returns_tree.tag_configure("pending", background="#fff3cd")
            self.returns_tree.tag_configure("processed", background="#d4edda")

            if not returns:
                messagebox.showinfo(
                    "معلومة", f"لا توجد مرتجعات للمنتج '{product_name}'"
                )

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر البحث: {str(e)}")

    def add_return_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة مرتجع جديد")
        dialog.geometry("600x500")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        main_frame = tk.Frame(dialog, bg="#f0f2f5")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            main_frame,
            text="إضافة مرتجع جديد",
            font=("Arial", 14, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        tk.Label(main_frame, text="رقم الفاتورة:", bg="#f0f2f5").pack(anchor="w")
        invoice_entry = tk.Entry(main_frame, font=("Arial", 12), relief="solid", bd=1)
        invoice_entry.pack(fill="x", pady=5)

        def search_invoice():
            invoice_number = invoice_entry.get().strip()
            if not invoice_number:
                messagebox.showwarning("تحذير", "يرجى إدخال رقم الفاتورة")
                return

            sales = db_exec(
                """
                SELECT s.product_id, p.name, s.qty, s.price, s.total
                FROM sales s
                JOIN products p ON s.product_id = p.id
                WHERE s.invoice_number = ?
            """,
                (invoice_number,),
                True,
            )

            if not sales:
                messagebox.showwarning("تحذير", "لم يتم العثور على فاتورة بهذا الرقم")
                return

            for item in product_tree.get_children():
                product_tree.delete(item)

            for sale in sales:
                product_tree.insert("", "end", values=sale)

        tk.Button(
            main_frame,
            text="🔍 بحث عن الفاتورة",
            command=search_invoice,
            bg="#4fc3f7",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(pady=5)

        tk.Label(main_frame, text="منتجات الفاتورة:", bg="#f0f2f5").pack(
            anchor="w", pady=(10, 5)
        )
        product_tree_frame = tk.Frame(main_frame, bg="#f0f2f5")
        product_tree_frame.pack(fill="x", pady=5)

        product_tree = ttk.Treeview(
            product_tree_frame,
            columns=("id", "name", "qty", "price", "total"),
            show="headings",
            height=6,
        )

        for col, text in zip(
            ("id", "name", "qty", "price", "total"),
            ("ID", "المنتج", "الكمية", "السعر", "الإجمالي"),
        ):
            product_tree.heading(col, text=text)
            product_tree.column(col, width=80)

        product_tree.pack(fill="x")

        tk.Label(main_frame, text="كمية المرتجع:", bg="#f0f2f5").pack(
            anchor="w", pady=(10, 5)
        )
        return_qty_entry = tk.Entry(
            main_frame, font=("Arial", 12), relief="solid", bd=1
        )
        return_qty_entry.pack(fill="x", pady=5)

        tk.Label(main_frame, text="سبب المرتجع:", bg="#f0f2f5").pack(
            anchor="w", pady=(10, 5)
        )
        reason_var = tk.StringVar(value="تالف")
        reasons = ["تالف", "خطأ في الطلب", "غير مرضي", "آخر"]
        reason_combo = ttk.Combobox(
            main_frame, textvariable=reason_var, values=reasons, state="readonly"
        )
        reason_combo.pack(fill="x", pady=5)

        def save_return():
            try:
                selection = product_tree.selection()
                if not selection:
                    messagebox.showwarning("تحذير", "يرجى اختيار منتج من الفاتورة")
                    return

                item = product_tree.item(selection[0])
                product_id, name, original_qty, price, total = item["values"]
                return_qty = int(return_qty_entry.get())
                reason = reason_var.get()
                invoice_number = invoice_entry.get().strip()

                if return_qty <= 0 or return_qty > int(original_qty):
                    messagebox.showerror("خطأ", "كمية المرتجع غير صحيحة")
                    return

                return_total = float(price) * return_qty

                db_exec(
                    """
                    INSERT INTO returns (invoice_number, product_id, qty, price, total, reason, processed_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        invoice_number,
                        product_id,
                        return_qty,
                        price,
                        return_total,
                        reason,
                        self.username,
                    ),
                )

                db_exec(
                    """
                    INSERT INTO notifications (title, message, notification_type)
                    VALUES (?, ?, ?)
                """,
                    (
                        "مرتجع جديد",
                        f"تم إضافة مرتجع للمنتج {name} بقيمة {return_total:.2f} ج.م",
                        "warning",
                    ),
                )

                messagebox.showinfo("تم", "تم إضافة المرتجع بنجاح وسيتم معالجته!")
                self.load_returns_data()
                dialog.destroy()

            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال كمية صحيحة")
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg="#f0f2f5")
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ المرتجع",
            command=save_return,
            bg="#81c784",
            fg="white",
            font=("Arial", 12),
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)
        tk.Button(
            btn_frame,
            text="إلغاء",
            command=dialog.destroy,
            bg="#ef5350",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

    def return_by_barcode(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("إرجاع منتج بالباركود")
        dialog.geometry("500x450")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        main_frame = tk.Frame(dialog, bg="#f0f2f5")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            main_frame,
            text="إرجاع منتج بالباركود",
            font=("Arial", 14, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        tk.Label(main_frame, text="باركود المنتج:", bg="#f0f2f5").pack(anchor="w")
        barcode_entry = tk.Entry(main_frame, font=("Arial", 12), relief="solid", bd=1)
        barcode_entry.pack(fill="x", pady=5)
        barcode_entry.focus()

        info_frame = tk.Frame(main_frame, bg="#f0f2f5")
        info_frame.pack(fill="x", pady=10)

        self.product_info_label = tk.Label(
            info_frame,
            text="أدخل الباركود لعرض معلومات المنتج",
            font=("Arial", 10),
            fg="gray",
            bg="#f0f2f5",
        )
        self.product_info_label.pack()

        def search_product():
            barcode = barcode_entry.get().strip()
            if not barcode:
                messagebox.showwarning("تحذير", "يرجى إدخال الباركود")
                return

            product = db_exec(
                """
                SELECT p.id, p.name, p.sell_price, p.quantity 
                FROM products p 
                WHERE p.barcode = ?
            """,
                (barcode,),
                True,
            )

            if product:
                product_id, name, price, stock = product[0]
                self.product_info_label.config(
                    text=f"المنتج: {name}\nالسعر: {price} ج.م\nالمخزون: {stock}",
                    fg="black",
                )
                self.current_product_id = product_id
                self.current_product_name = name
                self.current_product_price = price
            else:
                self.product_info_label.config(
                    text="لم يتم العثور على منتج بهذا الباركود", fg="red"
                )
                self.current_product_id = None

        tk.Button(
            main_frame,
            text="🔍 بحث عن المنتج",
            command=search_product,
            bg="#4fc3f7",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(pady=5)

        tk.Label(main_frame, text="كمية المرتجع:", bg="#f0f2f5").pack(
            anchor="w", pady=(10, 5)
        )
        return_qty_entry = tk.Entry(
            main_frame, font=("Arial", 12), relief="solid", bd=1
        )
        return_qty_entry.pack(fill="x", pady=5)

        tk.Label(main_frame, text="سبب المرتجع:", bg="#f0f2f5").pack(
            anchor="w", pady=(10, 5)
        )
        reason_var = tk.StringVar(value="تالف")
        reasons = ["تالف", "خطأ في الطلب", "غير مرضي", "آخر"]
        reason_combo = ttk.Combobox(
            main_frame, textvariable=reason_var, values=reasons, state="readonly"
        )
        reason_combo.pack(fill="x", pady=5)

        tk.Label(main_frame, text="رقم الفاتورة (اختياري):", bg="#f0f2f5").pack(
            anchor="w", pady=(10, 5)
        )
        invoice_entry = tk.Entry(main_frame, font=("Arial", 12), relief="solid", bd=1)
        invoice_entry.pack(fill="x", pady=5)

        def save_barcode_return():
            try:
                if (
                    not hasattr(self, "current_product_id")
                    or self.current_product_id is None
                ):
                    messagebox.showerror("خطأ", "يرجى البحث عن منتج صحيح أولاً")
                    return

                return_qty = int(return_qty_entry.get())
                reason = reason_var.get()
                invoice_number = invoice_entry.get().strip() or "بدون فاتورة"

                if return_qty <= 0:
                    messagebox.showerror(
                        "خطأ", "كمية المرتجع يجب أن تكون أكبر من الصفر"
                    )
                    return

                return_total = float(self.current_product_price) * return_qty

                db_exec(
                    """
                    INSERT INTO returns (invoice_number, product_id, qty, price, total, reason, processed_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        invoice_number,
                        self.current_product_id,
                        return_qty,
                        self.current_product_price,
                        return_total,
                        reason,
                        self.username,
                    ),
                )

                db_exec(
                    """
                    INSERT INTO notifications (title, message, notification_type)
                    VALUES (?, ?, ?)
                """,
                    (
                        "مرتجع جديد",
                        f"تم إضافة مرتجع للمنتج {self.current_product_name} بقيمة {return_total:.2f} ج.م",
                        "warning",
                    ),
                )

                messagebox.showinfo(
                    "تم",
                    f"تم إضافة المرتجع بنجاح!\nالمنتج: {self.current_product_name}\nالكمية: {return_qty}\nالقيمة: {return_total:.2f} ج.م",
                )
                self.load_returns_data()
                dialog.destroy()

            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال كمية صحيحة")
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg="#f0f2f5")
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ المرتجع",
            command=save_barcode_return,
            bg="#81c784",
            fg="white",
            font=("Arial", 12),
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)
        tk.Button(
            btn_frame,
            text="إلغاء",
            command=dialog.destroy,
            bg="#ef5350",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        barcode_entry.bind("<Return>", lambda e: search_product())

    def process_return(self):
        selection = self.returns_tree.selection()
        if not selection:
            messagebox.showwarning("تحذير", "يرجى اختيار مرتجع من الجدول")
            return

        item = self.returns_tree.item(selection[0])
        (
            return_id,
            invoice,
            product,
            qty,
            price,
            total,
            reason,
            date,
            status,
            processed_by,
        ) = item["values"]

        if status == "مكتمل":
            messagebox.showinfo("معلومة", "هذا المرتجع تم معالجته مسبقاً")
            return

        result = messagebox.askyesno(
            "معالجة المرتجع",
            f"هل تريد معالجة المرتجع للمنتج {product}؟\nالكمية: {qty}\nالقيمة: {total} ج.م",
        )

        if result:
            try:
                product_data = db_exec(
                    "SELECT id FROM products WHERE name=?", (product,), True
                )
                if not product_data:
                    messagebox.showerror("خطأ", "لم يتم العثور على المنتج")
                    return

                product_id = product_data[0][0]
                current_qty = db_exec(
                    "SELECT quantity FROM products WHERE id=?", (product_id,), True
                )[0][0]
                new_qty = current_qty + qty

                db_exec(
                    "UPDATE products SET quantity = ? WHERE id = ?",
                    (new_qty, product_id),
                )
                db_exec(
                    "UPDATE returns SET status = 'مكتمل', processed_by = ? WHERE id = ?",
                    (self.username, return_id),
                )

                db_exec(
                    """
                    INSERT INTO inventory_logs (product_id, change_type, old_quantity, new_quantity, change_amount, reason, created_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        product_id,
                        "مرتجع",
                        current_qty,
                        new_qty,
                        qty,
                        f"مرتجع - {reason}",
                        self.username,
                    ),
                )

                db_exec(
                    """
                    INSERT INTO notifications (title, message, notification_type)
                    VALUES (?, ?, ?)
                """,
                    ("مرتجع معالج", f"تم معالجة مرتجع للمنتج {product}", "success"),
                )

                messagebox.showinfo(
                    "تم", "تم معالجة المرتجع بنجاح وتمت إضافة الكمية للمخزون"
                )
                self.load_returns_data()

            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ أثناء المعالجة: {str(e)}")

    def generate_returns_report(self):
        try:
            total_returns = db_exec("SELECT COUNT(*) FROM returns", fetch=True)[0][0]
            pending_returns = db_exec(
                "SELECT COUNT(*) FROM returns WHERE status='معلق'", fetch=True
            )[0][0]
            completed_returns = db_exec(
                "SELECT COUNT(*) FROM returns WHERE status='مكتمل'", fetch=True
            )[0][0]
            total_return_value = (
                db_exec(
                    "SELECT SUM(total) FROM returns WHERE status='مكتمل'", fetch=True
                )[0][0]
                or 0
            )

            report = f"""
            📊 تقرير المرتجعات الشامل
            ===========================
            التاريخ: {datetime.now().strftime("%Y-%m-%d %H:%M")}
            
            📈 الإحصائيات:
            • إجمالي المرتجعات: {total_returns}
            • المرتجعات المعلقة: {pending_returns}
            • المرتجعات المكتملة: {completed_returns}
            • إجمالي قيمة المرتجعات: {total_return_value:.2f} ج.م
            
            🏷️ أسباب المرتجعات:
            """

            return_reasons = db_exec(
                """
                SELECT reason, COUNT(*) as count, SUM(total) as total_value
                FROM returns 
                WHERE status='مكتمل'
                GROUP BY reason
            """,
                fetch=True,
            )

            if return_reasons:
                for reason in return_reasons:
                    report += (
                        f"\n   - {reason[0]}: {reason[1]} مرتجع - {reason[2]:.2f} ج.م"
                    )

            top_returned_products = db_exec(
                """
                SELECT p.name, COUNT(*) as return_count, SUM(r.total) as total_value
                FROM returns r
                JOIN products p ON r.product_id = p.id
                WHERE r.status='مكتمل'
                GROUP BY p.name
                ORDER BY return_count DESC
                LIMIT 5
            """,
                fetch=True,
            )

            if top_returned_products:
                report += "\n\n🏆 أعلى 5 منتجات مرتجعة:\n"
                for i, product in enumerate(top_returned_products, 1):
                    report += f"   {i}. {product[0]} - {product[1]} مرتجع - {product[2]:.2f} ج.م\n"

            messagebox.showinfo("تقرير المرتجعات", report)

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر إنشاء التقرير: {str(e)}")

    def returns_reports(self):
        self.returns_management()

    # =======================
    # إدارة المصاريف اليومية
    # =======================
    def daily_expenses(self):
        if not self.check_permission("Cashier"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg="#f0f2f5")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            frame,
            text="💸 المصاريف اليومية",
            font=("Arial", 18, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        add_frame = tk.Frame(frame, relief="groove", bd=1, padx=15, pady=15, bg="white")
        add_frame.pack(fill="x", pady=10)

        tk.Label(
            add_frame,
            text="إضافة مصروف جديد:",
            font=("Arial", 12, "bold"),
            bg="white",
            fg="#1a2332",
        ).pack(anchor="w")

        row_frame = tk.Frame(add_frame, bg="white")
        row_frame.pack(fill="x", pady=5)

        tk.Label(row_frame, text="النوع:", bg="white").pack(side="left")
        expense_type_var = tk.StringVar(value="مصاريف")
        expense_types = ["مصاريف", "كهرباء", "ماء", "إيجار", "رواتب", "صيانة", "أخرى"]
        expense_combo = ttk.Combobox(
            row_frame,
            textvariable=expense_type_var,
            values=expense_types,
            state="readonly",
            width=15,
        )
        expense_combo.pack(side="left", padx=5)

        tk.Label(row_frame, text="المبلغ:", bg="white").pack(side="left", padx=(10, 0))
        expense_amount_entry = tk.Entry(
            row_frame, font=("Arial", 12), width=15, relief="solid", bd=1
        )
        expense_amount_entry.pack(side="left", padx=5)

        tk.Label(row_frame, text="الوصف:", bg="white").pack(side="left", padx=(10, 0))
        expense_desc_entry = tk.Entry(
            row_frame, font=("Arial", 12), width=25, relief="solid", bd=1
        )
        expense_desc_entry.pack(side="left", padx=5)

        def add_expense():
            try:
                expense_type = expense_type_var.get()
                amount = float(expense_amount_entry.get())
                description = expense_desc_entry.get().strip()

                if not description:
                    messagebox.showerror("خطأ", "يرجى إدخال وصف للمصروف")
                    return

                db_exec(
                    """
                    INSERT INTO daily_expenses (expense_type, amount, description, created_by)
                    VALUES (?, ?, ?, ?)
                """,
                    (expense_type, amount, description, self.username),
                )

                today = datetime.now().strftime("%Y-%m-%d")
                session = db_exec(
                    "SELECT id, total_expenses FROM daily_sessions WHERE session_date = ? AND is_closed = FALSE",
                    (today,),
                    True,
                )
                if session:
                    new_total = session[0][1] + amount
                    db_exec(
                        "UPDATE daily_sessions SET total_expenses = ? WHERE session_date = ? AND is_closed = FALSE",
                        (new_total, today),
                    )
                else:
                    db_exec(
                        "INSERT INTO daily_sessions (session_date, start_cash, total_expenses, is_closed) VALUES (?, 0, ?, FALSE)",
                        (today, amount),
                    )

                messagebox.showinfo("تم", "تم إضافة المصروف بنجاح!")
                self.load_expenses_data()
                expense_amount_entry.delete(0, tk.END)
                expense_desc_entry.delete(0, tk.END)

            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال مبلغ صحيح")
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        tk.Button(
            row_frame,
            text="➕ إضافة",
            command=add_expense,
            bg="#81c784",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=10)

        filter_frame = tk.Frame(frame, bg="#f0f2f5")
        filter_frame.pack(fill="x", pady=10)

        tk.Label(filter_frame, text="من تاريخ:", bg="#f0f2f5").pack(side="left")
        self.expense_start_date = tk.Entry(
            filter_frame, font=("Arial", 10), width=12, relief="solid", bd=1
        )
        self.expense_start_date.pack(side="left", padx=5)
        self.expense_start_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Label(filter_frame, text="إلى تاريخ:", bg="#f0f2f5").pack(
            side="left", padx=(10, 0)
        )
        self.expense_end_date = tk.Entry(
            filter_frame, font=("Arial", 10), width=12, relief="solid", bd=1
        )
        self.expense_end_date.pack(side="left", padx=5)
        self.expense_end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Button(
            filter_frame,
            text="🔍 تطبيق",
            command=self.load_expenses_data,
            bg="#4fc3f7",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg="#f0f2f5")
        tree_frame.pack(fill="both", expand=True)

        self.expenses_tree = ttk.Treeview(
            tree_frame,
            columns=("id", "type", "amount", "description", "date", "by"),
            show="headings",
            height=15,
        )

        headers = {
            "id": "ID",
            "type": "النوع",
            "amount": "المبلغ",
            "description": "الوصف",
            "date": "التاريخ",
            "by": "بواسطة",
        }

        for col, text in headers.items():
            self.expenses_tree.heading(col, text=text)
            self.expenses_tree.column(col, width=120)

        scrollbar = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.expenses_tree.yview
        )
        self.expenses_tree.configure(yscrollcommand=scrollbar.set)

        self.expenses_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.load_expenses_data()

        total_frame = tk.Frame(frame, bg="#f8f9fa", relief="raised", bd=1)
        total_frame.pack(fill="x", pady=10)

        self.total_expenses_var = tk.StringVar(value="إجمالي المصاريف: 0.00 ج.م")
        tk.Label(
            total_frame,
            textvariable=self.total_expenses_var,
            font=("Arial", 14, "bold"),
            bg="#f8f9fa",
            fg="#ef5350",
        ).pack(pady=10)

    def load_expenses_data(self):
        for item in self.expenses_tree.get_children():
            self.expenses_tree.delete(item)

        try:
            start_date = self.expense_start_date.get().strip()
            end_date = self.expense_end_date.get().strip()

            expenses = db_exec(
                """
                SELECT id, expense_type, amount, description, expense_date, created_by
                FROM daily_expenses
                WHERE DATE(expense_date) BETWEEN ? AND ?
                ORDER BY expense_date DESC
            """,
                (start_date, end_date),
                True,
            )

            total = 0
            for expense in expenses:
                self.expenses_tree.insert("", "end", values=expense)
                total += expense[2]

            self.total_expenses_var.set(f"إجمالي المصاريف: {total:.2f} ج.م")

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    # =======================
    # إدارة الرصيد
    # =======================
    def balance_management(self):
        if not self.check_permission("Cashier"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg="#f0f2f5")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            frame,
            text="💰 إدارة الرصيد (سيرياتل و MTN)",
            font=("Arial", 18, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        balance_settings = db_exec(
            """
            SELECT setting_key, setting_value 
            FROM settings 
            WHERE setting_key IN ('balance_buy_price', 'balance_sell_price')
        """,
            fetch=True,
        )

        buy_price = 1060
        sell_price = 1200

        for setting in balance_settings:
            if setting[0] == "balance_buy_price":
                buy_price = float(setting[1])
            elif setting[0] == "balance_sell_price":
                sell_price = float(setting[1])

        add_frame = tk.Frame(frame, relief="groove", bd=1, padx=15, pady=15, bg="white")
        add_frame.pack(fill="x", pady=10)

        tk.Label(
            add_frame,
            text="إدخال حركة رصيد:",
            font=("Arial", 12, "bold"),
            bg="white",
            fg="#1a2332",
        ).pack(anchor="w")

        row_frame = tk.Frame(add_frame, bg="white")
        row_frame.pack(fill="x", pady=5)

        tk.Label(row_frame, text="النوع:", bg="white").pack(side="left")
        balance_type_var = tk.StringVar(value="سيرياتل")
        balance_types = ["سيرياتل", "MTN"]
        balance_combo = ttk.Combobox(
            row_frame,
            textvariable=balance_type_var,
            values=balance_types,
            state="readonly",
            width=15,
        )
        balance_combo.pack(side="left", padx=5)

        tk.Label(row_frame, text="الرصيد أول اليوم:", bg="white").pack(
            side="left", padx=(10, 0)
        )
        start_balance_entry = tk.Entry(
            row_frame, font=("Arial", 12), width=15, relief="solid", bd=1
        )
        start_balance_entry.pack(side="left", padx=5)

        tk.Label(row_frame, text="الرصيد آخر اليوم:", bg="white").pack(
            side="left", padx=(10, 0)
        )
        end_balance_entry = tk.Entry(
            row_frame, font=("Arial", 12), width=15, relief="solid", bd=1
        )
        end_balance_entry.pack(side="left", padx=5)

        def add_balance():
            try:
                balance_type = balance_type_var.get()
                start_balance = float(start_balance_entry.get())
                end_balance = float(end_balance_entry.get())

                if start_balance < 0 or end_balance < 0:
                    messagebox.showerror("خطأ", "الرجاء إدخال أرقام صحيحة")
                    return

                sold_amount = start_balance - end_balance
                if sold_amount < 0:
                    sold_amount = 0

                profit = sold_amount * (sell_price - buy_price) / 1000

                db_exec(
                    """
                    INSERT INTO balance_transactions (balance_type, start_balance, end_balance, sold_amount, profit, created_by)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        balance_type,
                        start_balance,
                        end_balance,
                        sold_amount,
                        profit,
                        self.username,
                    ),
                )

                messagebox.showinfo(
                    "تم",
                    f"تم إضافة حركة الرصيد بنجاح!\nالنوع: {balance_type}\nالمبلغ المباع: {sold_amount:.2f}\nالربح: {profit:.2f} ج.م",
                )

                self.load_balance_data()
                start_balance_entry.delete(0, tk.END)
                end_balance_entry.delete(0, tk.END)

            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال أرقام صحيحة")
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        tk.Button(
            row_frame,
            text="➕ إضافة حركة",
            command=add_balance,
            bg="#81c784",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=10)

        price_frame = tk.Frame(frame, bg="#f8f9fa", relief="groove", bd=1)
        price_frame.pack(fill="x", pady=5)

        tk.Label(
            price_frame,
            text=f"سعر الشراء: {buy_price} ج.م لكل 1000 وحدة",
            font=("Arial", 11),
            bg="#f8f9fa",
            fg="#1a2332",
        ).pack(side="left", padx=20)
        tk.Label(
            price_frame,
            text=f"سعر البيع: {sell_price} ج.م لكل 1000 وحدة",
            font=("Arial", 11),
            bg="#f8f9fa",
            fg="#1a2332",
        ).pack(side="left", padx=20)
        tk.Label(
            price_frame,
            text=f"الربح لكل 1000: {sell_price - buy_price:.2f} ج.م",
            font=("Arial", 11),
            bg="#f8f9fa",
            fg="#4caf50",
        ).pack(side="left", padx=20)

        filter_frame = tk.Frame(frame, bg="#f0f2f5")
        filter_frame.pack(fill="x", pady=10)

        tk.Label(filter_frame, text="من تاريخ:", bg="#f0f2f5").pack(side="left")
        self.balance_start_date = tk.Entry(
            filter_frame, font=("Arial", 10), width=12, relief="solid", bd=1
        )
        self.balance_start_date.pack(side="left", padx=5)
        self.balance_start_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Label(filter_frame, text="إلى تاريخ:", bg="#f0f2f5").pack(
            side="left", padx=(10, 0)
        )
        self.balance_end_date = tk.Entry(
            filter_frame, font=("Arial", 10), width=12, relief="solid", bd=1
        )
        self.balance_end_date.pack(side="left", padx=5)
        self.balance_end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Button(
            filter_frame,
            text="🔍 تطبيق",
            command=self.load_balance_data,
            bg="#4fc3f7",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg="#f0f2f5")
        tree_frame.pack(fill="both", expand=True)

        self.balance_tree = ttk.Treeview(
            tree_frame,
            columns=("id", "type", "start", "end", "sold", "profit", "date", "by"),
            show="headings",
            height=15,
        )

        headers = {
            "id": "ID",
            "type": "النوع",
            "start": "الرصيد أول اليوم",
            "end": "الرصيد آخر اليوم",
            "sold": "المباع",
            "profit": "الربح",
            "date": "التاريخ",
            "by": "بواسطة",
        }

        for col, text in headers.items():
            self.balance_tree.heading(col, text=text)
            self.balance_tree.column(col, width=100)

        scrollbar = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.balance_tree.yview
        )
        self.balance_tree.configure(yscrollcommand=scrollbar.set)

        self.balance_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.load_balance_data()

        total_frame = tk.Frame(frame, bg="#f8f9fa", relief="raised", bd=1)
        total_frame.pack(fill="x", pady=10)

        self.total_balance_profit_var = tk.StringVar(
            value="إجمالي أرباح الرصيد: 0.00 ج.م"
        )
        tk.Label(
            total_frame,
            textvariable=self.total_balance_profit_var,
            font=("Arial", 14, "bold"),
            bg="#f8f9fa",
            fg="#4caf50",
        ).pack(pady=10)

    def load_balance_data(self):
        for item in self.balance_tree.get_children():
            self.balance_tree.delete(item)

        try:
            start_date = self.balance_start_date.get().strip()
            end_date = self.balance_end_date.get().strip()

            balances = db_exec(
                """
                SELECT id, balance_type, start_balance, end_balance, sold_amount, profit, transaction_date, created_by
                FROM balance_transactions
                WHERE DATE(transaction_date) BETWEEN ? AND ?
                ORDER BY transaction_date DESC
            """,
                (start_date, end_date),
                True,
            )

            total_profit = 0
            for balance in balances:
                self.balance_tree.insert("", "end", values=balance)
                total_profit += balance[5]

            self.total_balance_profit_var.set(
                f"إجمالي أرباح الرصيد: {total_profit:.2f} ج.م"
            )

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def balance_reports(self):
        self.balance_management()

    # =======================
    # التقارير
    # =======================
    def daily_report(self):
        if not self.check_permission("Reports"):
            return

        today = datetime.now().strftime("%Y-%m-%d")

        try:
            sales = (
                db_exec(
                    "SELECT SUM(final_amount) FROM invoices WHERE DATE(sale_date) = ?",
                    (today,),
                    True,
                )[0][0]
                or 0
            )
            expenses = (
                db_exec(
                    "SELECT SUM(amount) FROM daily_expenses WHERE DATE(expense_date) = ?",
                    (today,),
                    True,
                )[0][0]
                or 0
            )
            profit = (
                db_exec(
                    "SELECT SUM(profit) FROM sales WHERE DATE(sale_date) = ?",
                    (today,),
                    True,
                )[0][0]
                or 0
            )
            returns = (
                db_exec(
                    "SELECT SUM(total) FROM returns WHERE DATE(return_date) = ? AND status='مكتمل'",
                    (today,),
                    True,
                )[0][0]
                or 0
            )
            balance_profit = (
                db_exec(
                    "SELECT SUM(profit) FROM balance_transactions WHERE DATE(transaction_date) = ?",
                    (today,),
                    True,
                )[0][0]
                or 0
            )

            net_profit = profit + balance_profit - expenses - returns

            report = f"""
            📊 التقرير اليومي الشامل
            =========================
            التاريخ: {today}
            
            💰 المبيعات:
            • إجمالي المبيعات: {sales:.2f} ج.م
            • أرباح المبيعات: {profit:.2f} ج.م
            
            📱 الرصيد:
            • أرباح الرصيد: {balance_profit:.2f} ج.م
            
            💸 المصاريف:
            • إجمالي المصاريف: {expenses:.2f} ج.م
            
            🔄 المرتجعات:
            • قيمة المرتجعات: {returns:.2f} ج.م
            
            📈 صافي الربح:
            • صافي الربح اليومي: {net_profit:.2f} ج.م
            
            🎯 حالة الكاش:
            • المبيعات (كاش): {sales:.2f} ج.م
            • المصاريف: {expenses:.2f} ج.م
            • المرتجعات: {returns:.2f} ج.م
            • صافي الكاش: {sales - expenses - returns:.2f} ج.م
            """

            db_exec(
                """
                UPDATE daily_sessions 
                SET total_profit = ?, net_profit = ? 
                WHERE session_date = ? AND is_closed = FALSE
            """,
                (profit + balance_profit, net_profit, today),
            )

            messagebox.showinfo("التقرير اليومي", report)

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر إنشاء التقرير: {str(e)}")

    def reports_screen(self):
        if not self.check_permission("Reports"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg="#f0f2f5")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            frame,
            text="📊 التقارير الشاملة",
            font=("Arial", 18, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        stats_frame = tk.Frame(frame, bg="#f0f2f5")
        stats_frame.pack(fill="x", pady=20)

        try:
            total_products = db_exec("SELECT COUNT(*) FROM products", fetch=True)[0][0]
            total_sales = (
                db_exec("SELECT SUM(final_amount) FROM invoices", fetch=True)[0][0] or 0
            )
            total_profit = (
                db_exec("SELECT SUM(profit) FROM sales", fetch=True)[0][0] or 0
            )
            total_customers = db_exec("SELECT COUNT(*) FROM customers", fetch=True)[0][
                0
            ]
            today_sales = (
                db_exec(
                    "SELECT SUM(final_amount) FROM invoices WHERE DATE(sale_date) = DATE('now')",
                    fetch=True,
                )[0][0]
                or 0
            )
            total_inventory_value = (
                db_exec("SELECT SUM(quantity * buy_price) FROM products", fetch=True)[
                    0
                ][0]
                or 0
            )
            total_expenses = (
                db_exec("SELECT SUM(amount) FROM daily_expenses", fetch=True)[0][0] or 0
            )
            balance_profit = (
                db_exec("SELECT SUM(profit) FROM balance_transactions", fetch=True)[0][
                    0
                ]
                or 0
            )
        except:
            total_products = total_sales = total_profit = total_customers = (
                today_sales
            ) = 0
            total_inventory_value = total_expenses = balance_profit = 0

        stats_data = [
            ("إجمالي المنتجات", f"{total_products}", "#4fc3f7"),
            ("إجمالي المبيعات", f"{total_sales:.2f} ج.م", "#4dd0e1"),
            ("إجمالي الأرباح", f"{total_profit:.2f} ج.م", "#ffb74d"),
            ("أرباح الرصيد", f"{balance_profit:.2f} ج.م", "#ce93d8"),
            ("إجمالي المصاريف", f"{total_expenses:.2f} ج.م", "#ef5350"),
            (
                "صافي الأرباح",
                f"{total_profit + balance_profit - total_expenses:.2f} ج.م",
                "#81c784",
            ),
            ("إجمالي العملاء", f"{total_customers}", "#ce93d8"),
            ("مبيعات اليوم", f"{today_sales:.2f} ج.م", "#ffb74d"),
            ("قيمة المخزون", f"{total_inventory_value:.2f} ج.م", "#4dd0e1"),
        ]

        for i, (text, value, color) in enumerate(stats_data):
            stat_card = tk.Frame(stats_frame, relief="raised", bd=2, bg="white")
            stat_card.pack(side="left", padx=5, pady=5, fill="x", expand=True)
            tk.Label(
                stat_card, text=text, font=("Arial", 9), bg="white", fg="#78909c"
            ).pack(padx=10, pady=2)
            tk.Label(
                stat_card, text=value, font=("Arial", 12, "bold"), bg="white", fg=color
            ).pack(padx=10, pady=2)

        report_buttons_frame = tk.Frame(frame, bg="#f0f2f5")
        report_buttons_frame.pack(pady=20)

        reports = [
            ("📊 التقرير اليومي", self.daily_report, "#4fc3f7"),
            ("💸 تقارير المبيعات", self.sales_reports, "#4dd0e1"),
            ("📈 تقارير المخزون", self.inventory_reports, "#81c784"),
            ("🔄 تقارير المرتجعات", self.returns_reports, "#ffb74d"),
            ("💰 تقارير الرصيد", self.balance_reports, "#ce93d8"),
            ("📋 تقرير شامل", self.generate_full_report, "#ef5350"),
        ]

        for i, (text, command, color) in enumerate(reports):
            btn = tk.Button(
                report_buttons_frame,
                text=text,
                command=command,
                bg=color,
                fg="white",
                font=("Arial", 11),
                width=18,
                height=2,
                relief="flat",
                cursor="hand2",
                bd=0,
            )
            btn.grid(row=i // 3, column=i % 3, padx=5, pady=5)

    def generate_full_report(self):
        try:
            total_products = db_exec("SELECT COUNT(*) FROM products", fetch=True)[0][0]
            total_sales = (
                db_exec("SELECT SUM(final_amount) FROM invoices", fetch=True)[0][0] or 0
            )
            total_profit = (
                db_exec("SELECT SUM(profit) FROM sales", fetch=True)[0][0] or 0
            )
            total_customers = db_exec("SELECT COUNT(*) FROM customers", fetch=True)[0][
                0
            ]
            total_suppliers = db_exec("SELECT COUNT(*) FROM suppliers", fetch=True)[0][
                0
            ]
            total_expenses = (
                db_exec("SELECT SUM(amount) FROM daily_expenses", fetch=True)[0][0] or 0
            )
            balance_profit = (
                db_exec("SELECT SUM(profit) FROM balance_transactions", fetch=True)[0][
                    0
                ]
                or 0
            )
            total_returns = (
                db_exec(
                    "SELECT SUM(total) FROM returns WHERE status='مكتمل'", fetch=True
                )[0][0]
                or 0
            )

            report = f"""
            📋 التقرير الشامل للنظام
            =========================
            التاريخ: {datetime.now().strftime("%Y-%m-%d %H:%M")}
            
            📊 إحصائيات عامة:
            • إجمالي المنتجات: {total_products}
            • إجمالي العملاء: {total_customers}
            • إجمالي الموردين: {total_suppliers}
            
            💰 الإيرادات:
            • إجمالي المبيعات: {total_sales:.2f} ج.م
            • أرباح المبيعات: {total_profit:.2f} ج.م
            • أرباح الرصيد: {balance_profit:.2f} ج.م
            • إجمالي الأرباح: {total_profit + balance_profit:.2f} ج.م
            
            💸 المصاريف:
            • إجمالي المصاريف: {total_expenses:.2f} ج.م
            
            🔄 المرتجعات:
            • قيمة المرتجعات: {total_returns:.2f} ج.م
            
            📈 صافي الأرباح الإجمالي:
            • صافي الأرباح: {total_profit + balance_profit - total_expenses - total_returns:.2f} ج.م
            
            🏪 حالة المخزون:
            • قيمة المخزون: {db_exec('SELECT SUM(quantity * buy_price) FROM products', fetch=True)[0][0] or 0:.2f} ج.م
            """

            messagebox.showinfo("التقرير الشامل", report)

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر إنشاء التقرير: {str(e)}")

    def sales_reports(self):
        self.reports_screen()

    # =======================
    # إدارة المستخدمين
    # =======================
    def manage_users(self):
        if not self.check_permission("Admin"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg="#f0f2f5")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            frame,
            text="👥 إدارة المستخدمين",
            font=("Arial", 18, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        btn_frame = tk.Frame(frame, bg="#f0f2f5")
        btn_frame.pack(pady=10)

        tk.Button(
            btn_frame,
            text="➕ إضافة مستخدم",
            command=self.add_user_dialog,
            bg="#81c784",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg="#f0f2f5")
        tree_frame.pack(fill="both", expand=True)

        self.users_tree = ttk.Treeview(
            tree_frame,
            columns=("id", "username", "roles", "created_date"),
            show="headings",
            height=15,
        )

        headers = {
            "id": "ID",
            "username": "اسم المستخدم",
            "roles": "الصلاحيات",
            "created_date": "تاريخ الإنشاء",
        }

        for col, text in headers.items():
            self.users_tree.heading(col, text=text)
            self.users_tree.column(col, width=120)

        scrollbar = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.users_tree.yview
        )
        self.users_tree.configure(yscrollcommand=scrollbar.set)

        self.users_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.load_users_data()

    def load_users_data(self):
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)

        try:
            users = db_exec(
                "SELECT id, username, roles, created_date FROM users", fetch=True
            )
            for user in users:
                self.users_tree.insert("", "end", values=user)
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def add_user_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة مستخدم جديد")
        dialog.geometry("500x400")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        main_frame = tk.Frame(dialog, bg="#f0f2f5")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            main_frame,
            text="إضافة مستخدم جديد",
            font=("Arial", 14, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        tk.Label(main_frame, text="اسم المستخدم:", bg="#f0f2f5").pack(anchor="w")
        username_entry = tk.Entry(main_frame, font=("Arial", 12), relief="solid", bd=1)
        username_entry.pack(fill="x", pady=2)

        tk.Label(main_frame, text="كلمة المرور:", bg="#f0f2f5").pack(anchor="w")
        password_entry = tk.Entry(
            main_frame, show="*", font=("Arial", 12), relief="solid", bd=1
        )
        password_entry.pack(fill="x", pady=2)

        tk.Label(main_frame, text="تأكيد كلمة المرور:", bg="#f0f2f5").pack(anchor="w")
        confirm_password_entry = tk.Entry(
            main_frame, show="*", font=("Arial", 12), relief="solid", bd=1
        )
        confirm_password_entry.pack(fill="x", pady=2)

        tk.Label(main_frame, text="الصلاحيات:", bg="#f0f2f5").pack(
            anchor="w", pady=(10, 2)
        )

        roles_frame = tk.Frame(main_frame, bg="#f0f2f5")
        roles_frame.pack(fill="x", pady=5)

        roles_vars = {}
        roles_list = ["Admin", "Inventory", "Reports", "Cashier"]

        for role in roles_list:
            var = tk.BooleanVar()
            roles_vars[role] = var
            cb = tk.Checkbutton(roles_frame, text=role, variable=var, bg="#f0f2f5")
            cb.pack(side="left", padx=10)

        def save_user():
            try:
                username = username_entry.get().strip()
                password = password_entry.get()
                confirm_password = confirm_password_entry.get()

                if not username or not password:
                    messagebox.showerror("خطأ", "يرجى إدخال جميع الحقول")
                    return

                if password != confirm_password:
                    messagebox.showerror("خطأ", "كلمات المرور غير متطابقة")
                    return

                selected_roles = [role for role, var in roles_vars.items() if var.get()]
                if not selected_roles:
                    messagebox.showerror("خطأ", "يرجى اختيار صلاحية واحدة على الأقل")
                    return

                password_hash = hash_pwd(password)
                roles_str = ",".join(selected_roles)

                db_exec(
                    "INSERT INTO users (username, pwd_hash, roles) VALUES (?, ?, ?)",
                    (username, password_hash, roles_str),
                )

                messagebox.showinfo("تم", "تم إضافة المستخدم بنجاح!")
                self.load_users_data()
                dialog.destroy()

            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg="#f0f2f5")
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ المستخدم",
            command=save_user,
            bg="#81c784",
            fg="white",
            font=("Arial", 12),
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)
        tk.Button(
            btn_frame,
            text="إلغاء",
            command=dialog.destroy,
            bg="#ef5350",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

    # =======================
    # إدارة الخصومات
    # =======================
    def discounts_management(self):
        if not self.check_permission("Cashier"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg="#f0f2f5")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            frame,
            text="🎫 إدارة الخصومات والعروض",
            font=("Arial", 18, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        actions_frame = tk.Frame(frame, bg="#f0f2f5")
        actions_frame.pack(fill="x", pady=10)

        tk.Button(
            actions_frame,
            text="➕ إضافة خصم",
            command=self.add_discount_dialog,
            bg="#81c784",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tk.Button(
            actions_frame,
            text="🔄 تحديث",
            command=self.load_discounts_data,
            bg="#90a4ae",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg="#f0f2f5")
        tree_frame.pack(fill="both", expand=True)

        self.discounts_tree = ttk.Treeview(
            tree_frame,
            columns=("id", "product", "type", "value", "start", "end", "status"),
            show="headings",
            height=20,
        )

        headers = {
            "id": "ID",
            "product": "المنتج",
            "type": "نوع الخصم",
            "value": "القيمة",
            "start": "تاريخ البدء",
            "end": "تاريخ الانتهاء",
            "status": "الحالة",
        }

        for col, text in headers.items():
            self.discounts_tree.heading(col, text=text)
            self.discounts_tree.column(col, width=100)

        scrollbar = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.discounts_tree.yview
        )
        self.discounts_tree.configure(yscrollcommand=scrollbar.set)

        self.discounts_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.load_discounts_data()

    def load_discounts_data(self):
        for item in self.discounts_tree.get_children():
            self.discounts_tree.delete(item)

        try:
            discounts = db_exec(
                """
                SELECT d.id, COALESCE(p.name, 'جميع المنتجات'), d.discount_type, d.value, 
                       d.start_date, d.end_date, d.is_active
                FROM discounts d
                LEFT JOIN products p ON d.product_id = p.id
                ORDER BY d.created_date DESC
            """,
                fetch=True,
            )

            for discount in discounts:
                status = "🟢 نشط" if discount[6] else "🔴 غير نشط"
                tags = ("active",) if discount[6] else ("inactive",)
                self.discounts_tree.insert(
                    "", "end", values=(*discount[:6], status), tags=tags
                )

            self.discounts_tree.tag_configure("active", background="#d4edda")
            self.discounts_tree.tag_configure("inactive", background="#f8d7da")

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def add_discount_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة خصم جديد")
        dialog.geometry("500x400")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        main_frame = tk.Frame(dialog, bg="#f0f2f5")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            main_frame,
            text="إضافة خصم جديد",
            font=("Arial", 14, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        tk.Label(main_frame, text="المنتج (اختياري):", bg="#f0f2f5").pack(anchor="w")
        products = db_exec("SELECT id, name FROM products", fetch=True)
        product_var = tk.StringVar(value="جميع المنتجات")

        product_combo = ttk.Combobox(
            main_frame,
            textvariable=product_var,
            values=["جميع المنتجات"] + [f"{p[0]} - {p[1]}" for p in products],
            state="readonly",
        )
        product_combo.pack(fill="x", pady=5)

        tk.Label(main_frame, text="نوع الخصم:", bg="#f0f2f5").pack(anchor="w")
        discount_type_var = tk.StringVar(value="نسبة مئوية")
        discount_types = ["نسبة مئوية", "مبلغ ثابت"]
        discount_combo = ttk.Combobox(
            main_frame,
            textvariable=discount_type_var,
            values=discount_types,
            state="readonly",
        )
        discount_combo.pack(fill="x", pady=5)

        tk.Label(main_frame, text="قيمة الخصم:", bg="#f0f2f5").pack(anchor="w")
        value_entry = tk.Entry(main_frame, font=("Arial", 12), relief="solid", bd=1)
        value_entry.pack(fill="x", pady=5)

        tk.Label(main_frame, text="تاريخ البدء:", bg="#f0f2f5").pack(anchor="w")
        start_date_entry = tk.Entry(
            main_frame, font=("Arial", 12), relief="solid", bd=1
        )
        start_date_entry.pack(fill="x", pady=5)
        start_date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Label(main_frame, text="تاريخ الانتهاء:", bg="#f0f2f5").pack(anchor="w")
        end_date_entry = tk.Entry(main_frame, font=("Arial", 12), relief="solid", bd=1)
        end_date_entry.pack(fill="x", pady=5)
        end_date_entry.insert(
            0, (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        )

        def save_discount():
            try:
                product_text = product_var.get()
                discount_type = discount_type_var.get()
                value = float(value_entry.get())
                start_date = start_date_entry.get()
                end_date = end_date_entry.get()

                product_id = None
                if product_text != "جميع المنتجات":
                    product_id = int(product_text.split(" - ")[0])

                db_exec(
                    """
                    INSERT INTO discounts (product_id, discount_type, value, start_date, end_date)
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (product_id, discount_type, value, start_date, end_date),
                )

                messagebox.showinfo("تم", "تم إضافة الخصم بنجاح!")
                self.load_discounts_data()
                dialog.destroy()

            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال قيمة صحيحة للخصم")
            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg="#f0f2f5")
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ الخصم",
            command=save_discount,
            bg="#81c784",
            fg="white",
            font=("Arial", 12),
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)
        tk.Button(
            btn_frame,
            text="إلغاء",
            command=dialog.destroy,
            bg="#ef5350",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

    # =======================
    # إدارة الفواتير المطبوعة
    # =======================
    def print_invoices_manager(self):
        if not self.check_permission("Cashier"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg="#f0f2f5")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            frame,
            text="🖨️ إدارة الفواتير المطبوعة",
            font=("Arial", 18, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        search_frame = tk.Frame(frame, bg="#f0f2f5")
        search_frame.pack(fill="x", pady=10)

        tk.Label(search_frame, text="بحث:", bg="#f0f2f5").pack(side="left")
        self.print_search_entry = tk.Entry(
            search_frame, font=("Arial", 12), width=30, relief="solid", bd=1
        )
        self.print_search_entry.pack(side="left", padx=5)
        self.print_search_entry.bind(
            "<Return>", lambda e: self.search_printed_invoices()
        )

        tk.Button(
            search_frame,
            text="🔍 بحث",
            command=self.search_printed_invoices,
            bg="#4fc3f7",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg="#f0f2f5")
        tree_frame.pack(fill="both", expand=True)

        self.printed_tree = ttk.Treeview(
            tree_frame,
            columns=("id", "invoice_number", "print_date", "printed_by", "print_count"),
            show="headings",
            height=20,
        )

        headers = {
            "id": "ID",
            "invoice_number": "رقم الفاتورة",
            "print_date": "تاريخ الطباعة",
            "printed_by": "المستخدم",
            "print_count": "مرات الطباعة",
        }

        for col, text in headers.items():
            self.printed_tree.heading(col, text=text)
            self.printed_tree.column(col, width=120)

        scrollbar = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.printed_tree.yview
        )
        self.printed_tree.configure(yscrollcommand=scrollbar.set)

        self.printed_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.load_printed_invoices()

    def load_printed_invoices(self, search_term=None):
        for item in self.printed_tree.get_children():
            self.printed_tree.delete(item)

        try:
            if search_term:
                invoices = db_exec(
                    """
                    SELECT id, invoice_number, print_date, printed_by, print_count
                    FROM printed_invoices 
                    WHERE invoice_number LIKE ? OR printed_by LIKE ?
                """,
                    (f"%{search_term}%", f"%{search_term}%"),
                    True,
                )
            else:
                invoices = db_exec(
                    """
                    SELECT id, invoice_number, print_date, printed_by, print_count
                    FROM printed_invoices
                    ORDER BY print_date DESC
                """,
                    fetch=True,
                )

            for invoice in invoices:
                self.printed_tree.insert("", "end", values=invoice)
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def search_printed_invoices(self):
        search_term = self.print_search_entry.get().strip()
        self.load_printed_invoices(search_term)

    def barcode_scanner(self):
        if not self.check_permission("Cashier"):
            return

        barcode = simpledialog.askstring("مسح الباركود", "أدخل رقم الباركود:")
        if barcode:
            product = db_exec(
                "SELECT name, sell_price, quantity FROM products WHERE barcode=?",
                (barcode,),
                True,
            )
            if product:
                name, price, stock = product[0]
                messagebox.showinfo(
                    "نتيجة البحث",
                    f"المنتج: {name}\nالسعر: {price} ج.م\nالمخزون: {stock}",
                )
            else:
                messagebox.showwarning(
                    "غير موجود", "لم يتم العثور على منتج بهذا الباركود"
                )

    # =======================
    # الإشعارات
    # =======================
    def notifications_screen(self):
        if not self.check_permission("Admin"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg="#f0f2f5")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            frame,
            text="🔔 الإشعارات",
            font=("Arial", 18, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        actions_frame = tk.Frame(frame, bg="#f0f2f5")
        actions_frame.pack(fill="x", pady=10)

        tk.Button(
            actions_frame,
            text="📢 إضافة إشعار",
            command=self.add_notification_dialog,
            bg="#81c784",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tk.Button(
            actions_frame,
            text="🗑️ حذف الكل",
            command=self.clear_all_notifications,
            bg="#ef5350",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tk.Button(
            actions_frame,
            text="🔄 تحديث",
            command=self.load_notifications_data,
            bg="#90a4ae",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

        tree_frame = tk.Frame(frame, bg="#f0f2f5")
        tree_frame.pack(fill="both", expand=True)

        self.notifications_tree = ttk.Treeview(
            tree_frame,
            columns=("id", "title", "message", "type", "date", "read"),
            show="headings",
            height=20,
        )

        headers = {
            "id": "ID",
            "title": "العنوان",
            "message": "الرسالة",
            "type": "النوع",
            "date": "التاريخ",
            "read": "الحالة",
        }

        for col, text in headers.items():
            self.notifications_tree.heading(col, text=text)
            self.notifications_tree.column(col, width=120)

        scrollbar = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.notifications_tree.yview
        )
        self.notifications_tree.configure(yscrollcommand=scrollbar.set)

        self.notifications_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.load_notifications_data()

    def load_notifications_data(self):
        for item in self.notifications_tree.get_children():
            self.notifications_tree.delete(item)

        try:
            notifications = db_exec(
                """
                SELECT id, title, message, notification_type, created_date, is_read
                FROM notifications
                ORDER BY created_date DESC
            """,
                fetch=True,
            )

            for notification in notifications:
                read_status = "✅ مقروء" if notification[5] else "📌 غير مقروء"
                tags = ("unread",) if not notification[5] else ()
                self.notifications_tree.insert(
                    "", "end", values=(*notification[:5], read_status), tags=tags
                )

            self.notifications_tree.tag_configure("unread", background="#fff3cd")

        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر تحميل البيانات: {str(e)}")

    def add_notification_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة إشعار جديد")
        dialog.geometry("500x300")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        main_frame = tk.Frame(dialog, bg="#f0f2f5")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            main_frame,
            text="إضافة إشعار جديد",
            font=("Arial", 14, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        tk.Label(main_frame, text="العنوان:", bg="#f0f2f5").pack(anchor="w")
        title_entry = tk.Entry(main_frame, font=("Arial", 12), relief="solid", bd=1)
        title_entry.pack(fill="x", pady=5)

        tk.Label(main_frame, text="الرسالة:", bg="#f0f2f5").pack(anchor="w")
        message_entry = tk.Entry(main_frame, font=("Arial", 12), relief="solid", bd=1)
        message_entry.pack(fill="x", pady=5)

        tk.Label(main_frame, text="نوع الإشعار:", bg="#f0f2f5").pack(anchor="w")
        type_var = tk.StringVar(value="معلومة")
        types = ["معلومة", "تحذير", "نجاح", "خطأ"]
        type_combo = ttk.Combobox(
            main_frame, textvariable=type_var, values=types, state="readonly"
        )
        type_combo.pack(fill="x", pady=5)

        def save_notification():
            try:
                title = title_entry.get().strip()
                message = message_entry.get().strip()
                notification_type = type_var.get()

                if not title or not message:
                    messagebox.showerror("خطأ", "يرجى إدخال العنوان والرسالة")
                    return

                db_exec(
                    """
                    INSERT INTO notifications (title, message, notification_type)
                    VALUES (?, ?, ?)
                """,
                    (title, message, notification_type),
                )

                messagebox.showinfo("تم", "تم إضافة الإشعار بنجاح!")
                self.load_notifications_data()
                dialog.destroy()

            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ: {str(e)}")

        btn_frame = tk.Frame(main_frame, bg="#f0f2f5")
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ الإشعار",
            command=save_notification,
            bg="#81c784",
            fg="white",
            font=("Arial", 12),
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)
        tk.Button(
            btn_frame,
            text="إلغاء",
            command=dialog.destroy,
            bg="#ef5350",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

    def clear_all_notifications(self):
        result = messagebox.askyesno("تأكيد", "هل تريد حذف جميع الإشعارات؟")
        if result:
            db_exec("DELETE FROM notifications")
            self.load_notifications_data()
            messagebox.showinfo("تم", "تم حذف جميع الإشعارات")

    # =======================
    # إعدادات النظام
    # =======================
    def settings_screen(self):
        if not self.check_permission("Admin"):
            return

        self.clear_content_area()
        frame = tk.Frame(self.content_area, bg="#f0f2f5")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            frame,
            text="⚙️ إعدادات النظام",
            font=("Arial", 18, "bold"),
            bg="#f0f2f5",
            fg="#1a2332",
        ).pack(pady=10)

        settings_frame = tk.Frame(frame, bg="#f0f2f5")
        settings_frame.pack(fill="both", expand=True, pady=20)

        settings = db_exec(
            "SELECT setting_key, setting_value, description FROM settings", fetch=True
        )

        self.settings_entries = {}

        for i, (key, value, description) in enumerate(settings):
            setting_frame = tk.Frame(settings_frame, relief="groove", bd=1, bg="white")
            setting_frame.pack(fill="x", padx=10, pady=5)

            tk.Label(
                setting_frame,
                text=description,
                font=("Arial", 10, "bold"),
                bg="white",
                fg="#1a2332",
            ).pack(anchor="w", padx=5, pady=2)

            entry = tk.Entry(setting_frame, font=("Arial", 12), relief="solid", bd=1)
            entry.pack(fill="x", padx=5, pady=2)
            entry.insert(0, value)

            self.settings_entries[key] = entry

        def save_settings():
            try:
                for key, entry in self.settings_entries.items():
                    new_value = entry.get().strip()
                    db_exec(
                        "UPDATE settings SET setting_value = ? WHERE setting_key = ?",
                        (new_value, key),
                    )

                messagebox.showinfo("تم", "تم حفظ الإعدادات بنجاح!")

            except Exception as e:
                messagebox.showerror("خطأ", f"حدث خطأ أثناء حفظ الإعدادات: {str(e)}")

        btn_frame = tk.Frame(frame, bg="#f0f2f5")
        btn_frame.pack(pady=20)

        tk.Button(
            btn_frame,
            text="💾 حفظ الإعدادات",
            command=save_settings,
            bg="#81c784",
            fg="white",
            font=("Arial", 12),
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)
        tk.Button(
            btn_frame,
            text="🔄 إعادة تعيين",
            command=self.settings_screen,
            bg="#90a4ae",
            fg="white",
            relief="flat",
            cursor="hand2",
        ).pack(side="left", padx=5)

    def logout(self):
        self.root.destroy()
        LoginWindow().run()

    def run(self):
        self.root.mainloop()


# =========================
# تشغيل التطبيق
# =========================
if __name__ == "__main__":
    init_db()
    login_app = LoginWindow()
    login_app.run()
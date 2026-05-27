import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
import sqlite3
import datetime
import webbrowser
import urllib.parse
from fpdf import FPDF

# ==========================================
# 0. DARK MODE COLOR PALETTE
# ==========================================
BG_MAIN = "#121212"      # Deep background
BG_FRAME = "#1e1e1e"     # Slightly lighter panels
FG_TEXT = "#e0e0e0"      # Soft white text
BG_ENTRY = "#2d2d2d"     # Input box background
FG_ENTRY = "#ffffff"     # Input box text
ACCENT_BLUE = "#3b82f6"
ACCENT_GREEN = "#10b981"
ACCENT_RED = "#ef4444"

# ==========================================
# 1. DATABASE SETUP (Upgraded for GST & Profit)
# ==========================================
def setup_database():
    conn = sqlite3.connect('shop_inventory.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS Products (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, 
            cost_price REAL NOT NULL, selling_price REAL NOT NULL, 
            gst_rate REAL NOT NULL, stock INTEGER NOT NULL)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS Sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, 
            product_name TEXT NOT NULL, quantity INTEGER NOT NULL, 
            total_amount REAL NOT NULL, gst_amount REAL NOT NULL, profit REAL NOT NULL)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS Customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL, 
            phone TEXT, balance REAL DEFAULT 0.0)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS CashFlow (
            id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, 
            type TEXT NOT NULL, amount REAL NOT NULL, reason TEXT NOT NULL)''')
    conn.commit()
    conn.close()

# ==========================================
# 2. GLOBAL TREEVIEW (TABLE) STYLING
# ==========================================
def apply_dark_table_style(window):
    style = ttk.Style(window)
    style.theme_use("default")
    style.configure("Treeview", 
                    background=BG_ENTRY, 
                    foreground=FG_TEXT, 
                    rowheight=25, 
                    fieldbackground=BG_ENTRY,
                    borderwidth=0)
    style.map('Treeview', background=[('selected', ACCENT_BLUE)])
    style.configure("Treeview.Heading", 
                    background="#2d3748", 
                    foreground="white", 
                    font=("Arial", 11, "bold"),
                    borderwidth=1)

# ==========================================
# 3. CASH TRACKER LOGIC
# ==========================================
def record_cashflow():
    tx_type = type_var.get()
    try: amt = float(amount_entry.get())
    except ValueError:
        messagebox.showerror("Error", "Please enter a valid number for amount!")
        return
    reason = reason_entry.get().strip()
    if not reason: return
        
    conn = sqlite3.connect('shop_inventory.db')
    curr_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute("INSERT INTO CashFlow (date, type, amount, reason) VALUES (?, ?, ?, ?)", (curr_time, tx_type, amt, reason))
    conn.commit(); conn.close()
    messagebox.showinfo("Success", f"Recorded {tx_type}: ₹{amt:.2f}")
    amount_entry.delete(0, tk.END); reason_entry.delete(0, tk.END)

def view_cash_ledger():
    cash_window = tk.Toplevel(root); cash_window.title("Cash Ledger"); cash_window.geometry("700x400")
    cash_window.configure(bg=BG_MAIN)
    apply_dark_table_style(cash_window)
    
    columns = ("Date", "Type", "Amount (₹)", "Reason / Description")
    tree = ttk.Treeview(cash_window, columns=columns, show="headings")
    for col in columns: tree.heading(col, text=col)
    tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    conn = sqlite3.connect('shop_inventory.db'); cursor = conn.cursor()
    cursor.execute("SELECT date, type, amount, reason FROM CashFlow ORDER BY id DESC")
    for row in cursor.fetchall(): tree.insert("", tk.END, values=row)
    conn.close()

# ==========================================
# 4. DASHBOARD 
# ==========================================
def open_dashboard():
    dash_window = tk.Toplevel(root)
    dash_window.title("Dashboard - SUMITRA MULTI STORE")
    dash_window.geometry("550x650")
    dash_window.configure(bg=BG_MAIN)
    
    conn = sqlite3.connect('shop_inventory.db')
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(balance) FROM Customers")
    total_get = cursor.fetchone()[0] or 0.0
    cursor.execute("SELECT SUM(amount) FROM CashFlow WHERE type = 'Cash Out'")
    total_give = cursor.fetchone()[0] or 0.0
    cursor.execute("SELECT SUM(total_amount) FROM Sales")
    total_sales = cursor.fetchone()[0] or 0.0
    cursor.execute("SELECT SUM(profit) FROM Sales")
    total_profit = cursor.fetchone()[0] or 0.0
    conn.close()

    tk.Label(dash_window, text="SUMITRA MULTI STORE", font=("Arial", 16, "bold"), bg=BG_MAIN, fg=FG_TEXT).pack(pady=10)
    
    cards_frame = tk.Frame(dash_window, bg=BG_MAIN)
    cards_frame.pack(fill=tk.X, padx=15, pady=5)
    
    card_get = tk.Frame(cards_frame, bg=BG_FRAME, highlightbackground="#333", highlightthickness=1, bd=0)
    card_get.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
    tk.Label(card_get, text="↙ You'll Get", font=("Arial", 11), fg=ACCENT_GREEN, bg=BG_FRAME).pack(anchor="w", padx=10, pady=5)
    tk.Label(card_get, text=f"₹ {total_get:.2f}", font=("Arial", 16, "bold"), fg=FG_TEXT, bg=BG_FRAME).pack(anchor="w", padx=10, pady=5)
    
    card_give = tk.Frame(cards_frame, bg=BG_FRAME, highlightbackground="#333", highlightthickness=1, bd=0)
    card_give.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
    tk.Label(card_give, text="↗ You'll Give", font=("Arial", 11), fg=ACCENT_RED, bg=BG_FRAME).pack(anchor="w", padx=10, pady=5)
    tk.Label(card_give, text=f"₹ {total_give:.2f}", font=("Arial", 16, "bold"), fg=FG_TEXT, bg=BG_FRAME).pack(anchor="w", padx=10, pady=5)

    graph_box = tk.Frame(dash_window, bg=BG_FRAME, highlightbackground="#333", highlightthickness=1, bd=0)
    graph_box.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    tk.Label(graph_box, text="All-Time Sales & Profit", font=("Arial", 12, "bold"), bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=15, pady=10)
    tk.Label(graph_box, text="Total Revenue", font=("Arial", 10), fg="#a0aec0", bg=BG_FRAME).pack(anchor="center")
    tk.Label(graph_box, text=f"₹ {total_sales:.2f}", font=("Arial", 18, "bold"), fg=ACCENT_BLUE, bg=BG_FRAME).pack(anchor="center", pady=2)
    tk.Label(graph_box, text="Net Profit Earned", font=("Arial", 10), fg="#a0aec0", bg=BG_FRAME).pack(anchor="center", pady=(10,0))
    tk.Label(graph_box, text=f"₹ {total_profit:.2f}", font=("Arial", 18, "bold"), fg=ACCENT_GREEN, bg=BG_FRAME).pack(anchor="center", pady=2)

# ==========================================
# 5. CUSTOMER, PRODUCTS, AND PROFIT/SALES FILTER
# ==========================================
def add_customer():
    cust_name = cust_name_entry.get(); cust_phone = cust_phone_entry.get()
    if not cust_name: return
    conn = sqlite3.connect('shop_inventory.db')
    try:
        conn.execute("INSERT INTO Customers (name, phone, balance) VALUES (?, ?, 0.0)", (cust_name, cust_phone))
        conn.commit()
        messagebox.showinfo("Success", f"Customer '{cust_name}' registered!")
        cust_name_entry.delete(0, tk.END); cust_phone_entry.delete(0, tk.END)
    except sqlite3.IntegrityError: messagebox.showerror("Error", "Exists Already")
    finally: conn.close()

def view_khata():
    khata_window = tk.Toplevel(root); khata_window.title("Khata Ledger"); khata_window.geometry("500x350")
    khata_window.configure(bg=BG_MAIN)
    apply_dark_table_style(khata_window)
    
    columns = ("Name", "Phone", "Pending Balance (₹)")
    tree = ttk.Treeview(khata_window, columns=columns, show="headings")
    for col in columns: tree.heading(col, text=col)
    tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    conn = sqlite3.connect('shop_inventory.db'); cursor = conn.cursor()
    cursor.execute("SELECT name, phone, balance FROM Customers WHERE balance > 0")
    for row in cursor.fetchall(): tree.insert("", tk.END, values=row)
    conn.close()

def save_product():
    try:
        c_price = float(cost_entry.get())
        s_price = float(price_entry.get())
        gst = float(gst_entry.get())
        stk = int(stock_entry.get())
    except ValueError:
        messagebox.showerror("Error", "Please enter valid numbers for prices, GST, and stock.")
        return
    
    if not name_entry.get(): return
    conn = sqlite3.connect('shop_inventory.db')
    conn.execute("INSERT INTO Products (name, cost_price, selling_price, gst_rate, stock) VALUES (?, ?, ?, ?, ?)", 
                 (name_entry.get(), c_price, s_price, gst, stk))
    conn.commit(); conn.close()
    messagebox.showinfo("Saved", "Product added!")
    name_entry.delete(0, tk.END); cost_entry.delete(0, tk.END)
    price_entry.delete(0, tk.END); gst_entry.delete(0, tk.END); stock_entry.delete(0, tk.END)

def view_inventory():
    view_window = tk.Toplevel(root); view_window.title("Inventory"); view_window.geometry("700x350")
    view_window.configure(bg=BG_MAIN)
    apply_dark_table_style(view_window)
    
    columns = ("ID", "Name", "Cost (₹)", "Selling (₹)", "GST (%)", "Stock")
    tree = ttk.Treeview(view_window, columns=columns, show="headings")
    for col in columns: tree.heading(col, text=col); tree.column(col, anchor=tk.CENTER)
    tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    conn = sqlite3.connect('shop_inventory.db'); cursor = conn.cursor()
    cursor.execute("SELECT * FROM Products")
    for row in cursor.fetchall(): tree.insert("", tk.END, values=row)
    conn.close()

def view_sales():
    sales_window = tk.Toplevel(root)
    sales_window.title("Advanced Profit & Sales Tracker")
    sales_window.geometry("850x500")
    sales_window.configure(bg=BG_MAIN)
    
    top_frame = tk.Frame(sales_window, bg=BG_MAIN); top_frame.pack(pady=10)
    tk.Label(top_frame, text="Filter By:", font=("Arial", 12, "bold"), bg=BG_MAIN, fg=FG_TEXT).grid(row=0, column=0, padx=5)
    
    filter_combo = ttk.Combobox(top_frame, values=["All Time", "Today", "Yesterday", "This Month", "Custom Date"], state="readonly", font=("Arial", 11), width=15)
    filter_combo.current(0); filter_combo.grid(row=0, column=1, padx=5)
    
    tk.Label(top_frame, text="Custom Date (YYYY-MM-DD):", font=("Arial", 11), bg=BG_MAIN, fg=FG_TEXT).grid(row=0, column=2, padx=5)
    date_entry = tk.Entry(top_frame, font=("Arial", 11), width=12, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
    date_entry.grid(row=0, column=3, padx=5)

    apply_dark_table_style(sales_window)
    columns = ("Receipt ID", "Date", "Product Sold", "Qty", "Sales + GST (₹)", "Profit (₹)")
    tree = ttk.Treeview(sales_window, columns=columns, show="headings")
    for col in columns: tree.heading(col, text=col)
    tree.column("Product Sold", width=200); tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
    bottom_frame = tk.Frame(sales_window, bg=BG_MAIN); bottom_frame.pack(pady=10)
    total_sales_label = tk.Label(bottom_frame, text="Total Revenue: ₹0.00", font=("Arial", 14, "bold"), bg=BG_MAIN, fg=ACCENT_BLUE)
    total_sales_label.grid(row=0, column=0, padx=20)
    total_profit_label = tk.Label(bottom_frame, text="Total Profit: ₹0.00", font=("Arial", 14, "bold"), bg=BG_MAIN, fg=ACCENT_GREEN)
    total_profit_label.grid(row=0, column=1, padx=20)

    def apply_filter():
        for item in tree.get_children(): tree.delete(item)
        f_type = filter_combo.get(); c_date = date_entry.get().strip()
        conn = sqlite3.connect('shop_inventory.db'); cursor = conn.cursor()
        query = "SELECT id, date, product_name, quantity, total_amount, profit FROM Sales"
        params = ()
        
        today_str = datetime.datetime.now().strftime("%Y-%m-%d")
        yesterday_str = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        month_str = datetime.datetime.now().strftime("%Y-%m")
        
        if f_type == "Today": query += " WHERE date LIKE ?"; params = (today_str + "%",)
        elif f_type == "Yesterday": query += " WHERE date LIKE ?"; params = (yesterday_str + "%",)
        elif f_type == "This Month": query += " WHERE date LIKE ?"; params = (month_str + "%",)
        elif f_type == "Custom Date" and c_date: query += " WHERE date LIKE ?"; params = (c_date + "%",)
            
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        p_sales = 0.0; p_profit = 0.0
        for row in rows:
            tree.insert("", tk.END, values=row)
            p_sales += row[4]; p_profit += row[5] 
            
        total_sales_label.config(text=f"Total Revenue: ₹{p_sales:.2f}")
        total_profit_label.config(text=f"Total Profit: ₹{p_profit:.2f}")
        conn.close()

    tk.Button(top_frame, text="Search 🔍", command=apply_filter, bg="#2563eb", fg="white", font=("Arial", 11, "bold"), bd=0, padx=10, pady=2).grid(row=0, column=4, padx=10)
    apply_filter()

# ==========================================
# 6. FAST-BILLING & DIRECT WHATSAPP (WITH GST)
# ==========================================
def create_pdf_bill(cart_items, grand_total, date_str, customer_name, is_credit):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(190, 10, txt="SUMITRA MULTI STORE", ln=True, align='C')
    pdf.set_font("Arial", '', 10)
    pdf.cell(190, 8, txt=f"Date: {date_str} | Customer: {customer_name}", ln=True, align='C')
    pdf.cell(190, 8, txt=f"Payment: {'CREDIT (Udhaar)' if is_credit else 'CASH'}", ln=True, align='C')
    pdf.cell(190, 5, txt="-"*70, ln=True, align='C')
    
    pdf.set_font("Arial", 'B', 10)
    pdf.cell(70, 10, txt="Item Name", border=1)
    pdf.cell(30, 10, txt="Rate (Rs)", border=1, align='C')
    pdf.cell(20, 10, txt="Qty", border=1, align='C')
    pdf.cell(30, 10, txt="GST Amt", border=1, align='C')
    pdf.cell(40, 10, txt="Subtotal", border=1, align='C', ln=True)
    
    pdf.set_font("Arial", '', 10)
    for item in cart_items:
        pdf.cell(70, 10, txt=str(item[0]), border=1)  
        pdf.cell(30, 10, txt=f"{item[1]:.2f}", border=1, align='C') 
        pdf.cell(20, 10, txt=str(item[2]), border=1, align='C') 
        pdf.cell(30, 10, txt=f"{item[3]:.2f}", border=1, align='C') 
        pdf.cell(40, 10, txt=f"{item[4]:.2f}", border=1, align='C', ln=True) 
    
    pdf.cell(190, 10, txt="-"*70, ln=True, align='C')
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(150, 10, txt="GRAND TOTAL (Incl. GST):", align='R')
    pdf.cell(40, 10, txt=f"Rs. {grand_total:.2f}", align='C', ln=True)
    filename = f"Bill_{date_str.replace(':', '-').replace(' ', '_')}.pdf"
    pdf.output(filename)
    return filename

def open_billing_window():
    bill_window = tk.Toplevel(root)
    bill_window.title("Fast Billing System")
    bill_window.geometry("800x600")
    bill_window.configure(bg=BG_MAIN)
    cart_total = tk.DoubleVar(value=0.0)

    f_normal = ("Arial", 12)
    apply_dark_table_style(bill_window)

    top_frame = tk.Frame(bill_window, bg=BG_MAIN); top_frame.pack(pady=10)
    tk.Label(top_frame, text="Customer Name:", font=f_normal, bg=BG_MAIN, fg=FG_TEXT).grid(row=0, column=0, padx=5, pady=5)
    bill_name_entry = tk.Entry(top_frame, font=f_normal, width=18, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
    bill_name_entry.insert(0, "Walk-in Customer") 
    bill_name_entry.grid(row=0, column=1, padx=5, pady=5)
    
    tk.Label(top_frame, text="WhatsApp No:", font=f_normal, bg=BG_MAIN, fg=FG_TEXT).grid(row=0, column=2, padx=5, pady=5)
    bill_phone_entry = tk.Entry(top_frame, font=f_normal, width=18, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
    bill_phone_entry.grid(row=0, column=3, padx=5, pady=5)
    
    pay_var = tk.StringVar(value="Cash")
    tk.Radiobutton(top_frame, text="Cash", variable=pay_var, value="Cash", font=("Arial", 12, "bold"), bg=BG_MAIN, fg=ACCENT_GREEN, selectcolor="#2d2d2d").grid(row=1, column=1, pady=5)
    tk.Radiobutton(top_frame, text="Credit (Udhaar)", variable=pay_var, value="Credit", font=("Arial", 12, "bold"), bg=BG_MAIN, fg=ACCENT_RED, selectcolor="#2d2d2d").grid(row=1, column=2, pady=5)

    input_frame = tk.Frame(bill_window, bg=BG_MAIN); input_frame.pack(pady=10)
    tk.Label(input_frame, text="Product:", font=f_normal, bg=BG_MAIN, fg=FG_TEXT).grid(row=0, column=0)
    search_entry = tk.Entry(input_frame, width=15, font=f_normal, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white"); search_entry.grid(row=0, column=1, padx=5)
    tk.Label(input_frame, text="Qty:", font=f_normal, bg=BG_MAIN, fg=FG_TEXT).grid(row=0, column=2)
    qty_entry = tk.Entry(input_frame, width=5, font=f_normal, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white"); qty_entry.grid(row=0, column=3, padx=5)

    columns = ("Name", "Base Price", "Qty", "GST (₹)", "Subtotal")
    cart_tree = ttk.Treeview(bill_window, columns=columns, show="headings", height=8)
    for col in columns: cart_tree.heading(col, text=col); cart_tree.column(col, anchor=tk.CENTER)
    cart_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    total_label = tk.Label(bill_window, text="Grand Total: ₹0.00", font=("Arial", 16, "bold"), bg=BG_MAIN, fg=FG_TEXT)
    total_label.pack(anchor="w", padx=20, pady=5)

    def add_to_cart():
        prod = search_entry.get()
        try: qty = int(qty_entry.get())
        except ValueError: return
        conn = sqlite3.connect('shop_inventory.db')
        res = conn.execute("SELECT selling_price, gst_rate, stock FROM Products WHERE name = ?", (prod,)).fetchone()
        conn.close()
        if res and qty <= res[2]:
            base_price = res[0] * qty
            gst_amt = base_price * (res[1] / 100)
            subtotal = base_price + gst_amt
            
            cart_tree.insert("", tk.END, values=(prod, res[0], qty, round(gst_amt, 2), round(subtotal, 2)))
            cart_total.set(cart_total.get() + subtotal)
            total_label.config(text=f"Grand Total: ₹{cart_total.get():.2f}")
            search_entry.delete(0, tk.END); qty_entry.delete(0, tk.END)

    def checkout():
        if len(cart_tree.get_children()) == 0: return
        c_name = bill_name_entry.get().strip(); c_phone = bill_phone_entry.get().strip()
        is_credit = (pay_var.get() == "Credit")
        if is_credit and (not c_name or c_name == "Walk-in Customer"):
            messagebox.showerror("Error", "You must type a real Name to give Udhaar!")
            return

        conn = sqlite3.connect('shop_inventory.db'); cursor = conn.cursor()
        curr_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        pdf_items = []

        for item in cart_tree.get_children():
            v = cart_tree.item(item, 'values')
            name = v[0]; price = float(v[1]); qty = int(v[2]); gst_amt = float(v[3]); subtotal = float(v[4])
            
            c_price = conn.execute("SELECT cost_price FROM Products WHERE name=?", (name,)).fetchone()[0]
            profit = (price - c_price) * qty 
            
            pdf_items.append((name, price, qty, gst_amt, subtotal))
            conn.execute("UPDATE Products SET stock = stock - ? WHERE name = ?", (qty, name))
            conn.execute("INSERT INTO Sales (date, product_name, quantity, total_amount, gst_amount, profit) VALUES (?, ?, ?, ?, ?, ?)", 
                         (curr_time, name, qty, subtotal, gst_amt, profit))

        if is_credit:
            cursor.execute("SELECT id FROM Customers WHERE name=?", (c_name,))
            if not cursor.fetchone():
                conn.execute("INSERT INTO Customers (name, phone, balance) VALUES (?, ?, 0.0)", (c_name, c_phone))
            conn.execute("UPDATE Customers SET balance = balance + ? WHERE name = ?", (cart_total.get(), c_name))
            
        conn.commit(); conn.close()
        
        saved_file = create_pdf_bill(pdf_items, cart_total.get(), curr_time, c_name, is_credit)
        messagebox.showinfo("Success", f"Bill Generated: {saved_file}")
        
        if c_phone:
            send_wa = messagebox.askyesno("WhatsApp Receipt", f"Do you want to send a digital receipt to {c_phone}?")
            if send_wa:
                if not c_phone.startswith("+"): c_phone = "+91" + c_phone
                wa_message = f"🧾 *SUMITRA MULTI STORE*\n\nHello {c_name},\nThank you for shopping with us!\n\n*Total Amount:* ₹{cart_total.get():.2f} (Incl. GST)\n*Payment Mode:* {'Credit' if is_credit else 'Cash'}\n*Date:* {curr_time}\n\nHave a great day!"
                encoded_msg = urllib.parse.quote(wa_message)
                wa_url = f"https://web.whatsapp.com/send?phone={c_phone}&text={encoded_msg}"
                webbrowser.open(wa_url)
                
        bill_window.destroy()

    tk.Button(input_frame, text="Add Item", command=add_to_cart, bg="#3b82f6", fg="white", font=f_normal, bd=0, padx=10, pady=2).grid(row=0, column=4, padx=5)
    tk.Button(bill_window, text="Complete Sale & Send Bill", command=checkout, bg="#10b981", fg="white", font=("Arial", 14, "bold"), height=2, bd=0).pack(fill=tk.X, padx=20, pady=10)

# ==========================================
# 7. APP EXECUTION INITIALIZATION
# ==========================================
setup_database()

root = tk.Tk()
root.title("Vyapar Pro Clone - SUMITRA MULTI STORE")
root.geometry("850x650")
root.configure(bg=BG_MAIN) # Core background color

f_lbl = ("Arial", 12)
f_box = ("Arial", 12)
f_btn = ("Arial", 11, "bold")

# LEFT FRAME
frame_left = tk.Frame(root, bg=BG_FRAME)
frame_left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=15)

tk.Label(frame_left, text="Inventory Manager", font=("Arial", 14, "bold", "underline"), bg=BG_FRAME, fg=FG_TEXT).pack(pady=5)

tk.Label(frame_left, text="Product Name:", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=10)
name_entry = tk.Entry(frame_left, font=f_box, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
name_entry.pack(fill=tk.X, pady=2, padx=10)

tk.Label(frame_left, text="Cost Price (₹):", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=10)
cost_entry = tk.Entry(frame_left, font=f_box, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
cost_entry.pack(fill=tk.X, pady=2, padx=10)

tk.Label(frame_left, text="Selling Price (₹):", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=10)
price_entry = tk.Entry(frame_left, font=f_box, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
price_entry.pack(fill=tk.X, pady=2, padx=10)

tk.Label(frame_left, text="GST Rate (%):", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=10)
gst_entry = tk.Entry(frame_left, font=f_box, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
gst_entry.pack(fill=tk.X, pady=2, padx=10)

tk.Label(frame_left, text="Stock:", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=10)
stock_entry = tk.Entry(frame_left, font=f_box, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
stock_entry.pack(fill=tk.X, pady=2, padx=10)

tk.Button(frame_left, text="Save Product", command=save_product, font=f_btn, bg="#475569", fg="white", bd=0, pady=5).pack(fill=tk.X, pady=10, padx=10)
tk.Button(frame_left, text="View Inventory 📦", command=view_inventory, font=f_btn, bg="#3b82f6", fg="white", bd=0, pady=5).pack(fill=tk.X, pady=2, padx=10)
tk.Button(frame_left, text="View Sales & Profit 📈", command=view_sales, font=f_btn, bg="#10b981", fg="white", bd=0, pady=5).pack(fill=tk.X, pady=2, padx=10)
tk.Button(frame_left, text="Open Dashboard 📊", command=open_dashboard, font=f_btn, bg="#f59e0b", fg="white", bd=0, pady=5).pack(fill=tk.X, pady=10, padx=10)

# RIGHT FRAME
frame_right = tk.Frame(root, bg=BG_FRAME)
frame_right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=15, pady=15)

tk.Label(frame_right, text="Khata Manager", font=("Arial", 14, "bold", "underline"), bg=BG_FRAME, fg=FG_TEXT).pack(pady=5)

tk.Label(frame_right, text="Customer Name:", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=10)
cust_name_entry = tk.Entry(frame_right, font=f_box, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
cust_name_entry.pack(fill=tk.X, pady=2, padx=10)

tk.Label(frame_right, text="Phone Number:", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=10)
cust_phone_entry = tk.Entry(frame_right, font=f_box, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
cust_phone_entry.pack(fill=tk.X, pady=2, padx=10)

tk.Button(frame_right, text="Register Customer (Optional)", command=add_customer, font=f_btn, bg="#475569", fg="white", bd=0, pady=5).pack(fill=tk.X, pady=5, padx=10)
tk.Button(frame_right, text="View Khata 📒", command=view_khata, font=f_btn, bg="#f97316", fg="white", bd=0, pady=5).pack(fill=tk.X, pady=2, padx=10)

tk.Label(frame_right, text="Shop Daily Cash Flow", font=("Arial", 14, "bold", "underline"), bg=BG_FRAME, fg=FG_TEXT).pack(pady=15)
type_var = tk.StringVar(value="Cash Out")

tk.Radiobutton(frame_right, text="Received Cash In", variable=type_var, value="Cash In", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT, selectcolor="#2d2d2d", activebackground=BG_FRAME, activeforeground=FG_TEXT).pack(anchor="w", padx=10)
tk.Radiobutton(frame_right, text="Paid Cash Out (Expense)", variable=type_var, value="Cash Out", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT, selectcolor="#2d2d2d", activebackground=BG_FRAME, activeforeground=FG_TEXT).pack(anchor="w", padx=10)

tk.Label(frame_right, text="Amount (₹):", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=10)
amount_entry = tk.Entry(frame_right, font=f_box, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
amount_entry.pack(fill=tk.X, pady=2, padx=10)

tk.Label(frame_right, text="Reason / Description:", font=f_lbl, bg=BG_FRAME, fg=FG_TEXT).pack(anchor="w", padx=10)
reason_entry = tk.Entry(frame_right, font=f_box, bg=BG_ENTRY, fg=FG_ENTRY, insertbackground="white")
reason_entry.pack(fill=tk.X, pady=2, padx=10)

tk.Button(frame_right, text="Save Entry 💾", command=record_cashflow, font=f_btn, bg="#10b981", fg="white", bd=0, pady=5).pack(fill=tk.X, pady=5, padx=10)
tk.Button(frame_right, text="View Expense Ledger 📉", command=view_cash_ledger, font=f_btn, bg="#64748b", fg="white", bd=0, pady=5).pack(fill=tk.X, pady=2, padx=10)

tk.Button(root, text="CREATE FAST BILL 🧾", command=open_billing_window, bg="#8b5cf6", fg="white", font=("Arial", 14, "bold"), height=2, bd=0).pack(side=tk.BOTTOM, fill=tk.X, padx=15, pady=15)

root.mainloop()
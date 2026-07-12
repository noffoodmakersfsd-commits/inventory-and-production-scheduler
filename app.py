import streamlit as st
import pandas as pd
import database
import engine

# Page configurations
st.set_page_config(page_title="Smart Factory OS", page_icon="🏭", layout="wide")

# CSS for dashboard styling
st.markdown("""
    <style>
    .reportview-container { background: #f5f7f9; }
    .stButton>button { width: 100%; border-radius: 6px; }
    div.stButton > button:first-child {
        background-color: #2e7d32;
        color: white;
    }
    </style>
""", unsafe_allow_html=True)

# --- INITIALIZE LOGIN & PASSWORD STATES ---
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'master_username' not in st.session_state:
    st.session_state.master_username = "admin"
if 'master_password' not in st.session_state:
    st.session_state.master_password = "admin123"

def login_page():
    st.markdown("<h2 style='text-align: center;'>🔐 Factory Management System Login</h2>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        with st.form("login_form"):
            username = st.text_input("Username:")
            password = st.text_input("Password:", type="password")
            submit_login = st.form_submit_button("Sign In")
            
            if submit_login:
                if username == st.session_state.master_username and password == st.session_state.master_password:
                    st.session_state.logged_in = True
                    st.success("🎉 Login Successful!")
                    st.rerun()
                else:
                    st.error("❌ Invalid Username or Password. Please try again.")

# Check if user is logged in
if not st.session_state.logged_in:
    login_page()
else:
    # --- MAIN APPLICATION ---
    title_col, logout_col = st.columns([6, 1])
    with title_col:
        st.title("🏭 Smart Factory Inventory & Production Scheduler")
        st.write(f"**Current Date & Session:** {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}")
    with logout_col:
        st.write("")
        st.write("")
        if st.button("🚪 Logout"):
            st.session_state.logged_in = False
            st.rerun()
            
    st.write("---")

    # --- SIDEBAR NAVIGATION PANEL ---
    st.sidebar.header("Navigation Panel")
    st.sidebar.subheader("Go To:")
    page = st.sidebar.radio(
        "Select Screen:",
        [
            "📊 Stock Dashboard", 
            "📦 Place New Order", 
            "⚙️ Production Floor & Orders Log", 
            "👤 Add New Customer", 
            "🍏 Add New Item / Product", 
            "⚙️ System Settings",
            "👤 About Developer"
        ]
    )

    if 'order_cart' not in st.session_state:
        st.session_state.order_cart = []
    if 'selected_customer' not in st.session_state:
        st.session_state.selected_customer = None

    # ==========================================
    # 1. STOCK DASHBOARD
    # ==========================================
    if page == "📊 Stock Dashboard":
        st.subheader("📋 Current Raw Materials & Finished Goods Inventory")
        
        raw_data = database.fetch_all_inventory()
        if raw_data:
            df_stock = pd.DataFrame(raw_data)
            
            total_items = len(df_stock)
            low_stock_count = len(df_stock[df_stock['current_stock'] <= df_stock['safety_stock']])
            
            kpi1, kpi2 = st.columns(2)
            kpi1.metric("Total Registered Products", total_items)
            kpi2.metric("Low Stock Alerts 🚨", low_stock_count, delta=-int(low_stock_count), delta_color="inverse")
            
            st.write("---")
            df_display = df_stock[['id', 'item_name', 'packing', 'category', 'current_stock', 'safety_stock', 'unit']]
            df_display.columns = ['ID', 'Item Name', 'Packing', 'Category', 'Current Stock', 'Safety Limit', 'Unit']
            st.dataframe(df_display, use_container_width=True, hide_index=True)
        else:
            st.info("No stock data found. Please add products from the 'Add New Item / Product' tab.")

    # ==========================================
    # 2. PLACE NEW ORDER
    # ==========================================
    elif page == "📦 Place New Order":
        st.subheader("🛒 Create Multi-Item Client Order Invoice")
        
        cust_list = database.fetch_all_customers()
        if not cust_list:
            st.warning("Please register at least one customer first before placing an order.")
        else:
            cust_names = [c['customer_name'] for c in cust_list]
            st.session_state.selected_customer = st.selectbox("Select Client / Distributor:", cust_names)
            
            st.write("---")
            st.write("### Add Items to Cart:")
            
            inv_list = database.fetch_all_inventory()
            inv_names = [i['item_name'] for i in inv_list]
            
            if not inv_names:
                st.error("No items found in stock database to sell.")
            else:
                col_i1, col_i2 = st.columns([3, 1])
                selected_item = col_i1.selectbox("Choose Product:", inv_names)
                order_qty = col_i2.number_input("Quantity:", min_value=1, value=100)
                
                if st.button("➕ Add Item to Order Invoice List"):
                    st.session_state.order_cart.append({
                        'item_name': selected_item,
                        'quantity': order_qty
                    })
                    st.toast(f"{selected_item} added to layout!")
            
            if st.session_state.order_cart:
                st.write("### Current Order Preview:")
                df_cart = pd.DataFrame(st.session_state.order_cart)
                st.dataframe(df_cart, use_container_width=True)
                
                c_btn1, c_btn2 = st.columns(2)
                if c_btn1.button("🗑️ Clear Entire Cart"):
                    st.session_state.order_cart = []
                    st.rerun()
                    
                if c_btn2.button("💾 Confirm & Save Full Order"):
                    st.subheader("⚙️ Processing Order Items through Core Engine:")
                    for i, cart_item in enumerate(st.session_state.order_cart, 1):
                        res = engine.process_new_order(
                            st.session_state.selected_customer,
                            cart_item['item_name'],
                            cart_item['quantity']
                        )
                        st.success(f"Item {i}: **{cart_item['item_name']}** -> {res}")
                    st.session_state.order_cart = []
                    st.balloons()

    # ==========================================
    # 3. PRODUCTION FLOOR & ORDERS LOG
    # ==========================================
    elif page == "⚙️ Production Floor & Orders Log":
        st.write("## 📝 Active Production Requirements")
        
        prod_data = database.fetch_pending_production()
        
        if prod_data:
            df_pending = pd.DataFrame(prod_data)[['schedule_id', 'item_name', 'qty_to_produce', 'status']]
            df_pending.columns = ['Order ID', 'Product Item Name', 'Required Target Qty', 'Current Status']
            
            # Pure Digital Infrastructure (No physical ink printing button)
            csv_data = df_pending.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Export Log to CSV",
                data=csv_data,
                file_name="factory_production_list.csv",
                mime="text/csv"
            )
            
            st.write("")
            st.dataframe(df_pending, use_container_width=True, hide_index=True)
            
            st.write("---")
            st.subheader("✅ Complete/Fulfill Active Orders")
            st.write("Production complete hone par neeche se order id select karke system update karein:")
            
            order_ids = [str(task['schedule_id']) for task in prod_data]
            selected_done_id = st.selectbox("Select Order ID to Mark Complete:", order_ids)
            
            if st.button("Mark Selected Order As Completed & Update Stock"):
                conn = database.get_connection()
                cursor = conn.cursor()
                # Local architecture placeholder fixed here
                cursor.execute("UPDATE orders SET status='Fulfilled' WHERE id=?;", (selected_done_id,))
                conn.commit()
                cursor.close()
                conn.close()
                st.success(f"Order ID {selected_done_id} updated successfully!")
                st.rerun()
        else:
            st.info("No active production tasks found on the floor. Everything is up to date!")
            
        st.write("---")
        st.write("## 📋 Grouped Order History Log")
        all_orders = database.fetch_all_orders()
        
        if all_orders:
            df_orders = pd.DataFrame(all_orders)
            st.dataframe(df_orders, use_container_width=True, hide_index=True)
        else:
            st.info("No orders found in database logs.")

    # ==========================================
    # 4. MANAGE CUSTOMERS
    # ==========================================
    elif page == "👤 Add New Customer":
        st.subheader("👤 Register & Manage Customers")
        
        with st.form("add_customer_form", clear_on_submit=True):
            cc1, cc2 = st.columns(2)
            c_name = cc1.text_input("Customer/Client Name:")
            c_phone = cc2.text_input("Phone Number:")
            c_address = st.text_area("Business Address:")
            
            submit_cust = st.form_submit_button("Register Customer")
            if submit_cust and c_name:
                if database.insert_customer(customer_name=c_name, phone=c_phone, address=c_address):
                    st.success(f"✔️ {c_name} Registered successfully!")
                    st.rerun()
                else:
                    st.error("Registration failed or customer already exists.")

        st.write("---")
        st.subheader("👥 Registered Customers Directory Chart")
        
        search_cust = st.text_input("🔍 Search Customer by Name:", placeholder="Type client name to filter...")
        cust_list = database.fetch_all_customers()
        
        if cust_list:
            if search_cust:
                cust_list = [c for c in cust_list if search_cust.lower() in c['customer_name'].lower()]
                
            if not cust_list:
                st.info("No matching customers found.")
                
            for idx, cust in enumerate(cust_list):
                with st.container():
                    cx1, cx2, cx3, cx4 = st.columns([2, 2, 1, 2])
                    cx1.markdown(f"👤 **{cust['customer_name']}**")
                    cx2.text(f"📞 {cust['phone']}")
                    
                    if cx3.button("🗑️ Remove", key=f"del_cust_{cust['id']}_{idx}"):
                        database.delete_customer_record(cust['id'])
                        st.toast("Customer deleted successfully!")
                        st.rerun()
                        
                    with cx4.expander("✏️ Edit Profile"):
                        with st.form(f"edit_cust_form_{cust['id']}_{idx}"):
                            u_cname = st.text_input("Edit Name:", value=cust['customer_name'])
                            u_cphone = st.text_input("Edit Phone:", value=cust['phone'])
                            u_caddr = st.text_area("Edit Address:", value=cust['address'])
                            
                            if st.form_submit_button("Save Updates"):
                                database.update_customer_record(cust['id'], u_cname, u_cphone, cust.get('email', 'N/A'), u_caddr)
                                st.success("Profile Updated!")
                                st.rerun()
                st.markdown("<hr style='margin:0.5em 0px; border-color:#eee;' />", unsafe_allow_html=True)
        else:
            st.info("No registered customers found.")

    # ==========================================
    # 5. MANAGE PRODUCTS INVENTORY
    # ==========================================
    elif page == "🍏 Add New Item / Product":
        st.subheader("🍏 Add & Manage Factory Products")
        
        with st.form("add_item_form", clear_on_submit=True):
            col1, col2, col3 = st.columns(3)
            new_name = col1.text_input("Product Name:")
            new_packing = col2.text_input("Packing (e.g., 100g, 1kg):")
            new_cat = col3.selectbox("Category:", ["Toffee", "Bubble Gum", "Chocolates", "Apparel", "Others"])
            
            col4, col5 = st.columns(2)
            new_unit = col4.text_input("Unit Type:", value="Jars")
            new_safety = col5.number_input("Safety Stock Limit:", min_value=1, value=50)
            
            submit_item = st.form_submit_button("Save Product to System")
            if submit_item and new_name:
                if database.insert_inventory(new_name, new_packing, new_cat, new_unit, new_safety):
                    st.success(f"✔️ {new_name} added successfully!")
                    st.rerun()
                else:
                    st.error("Error: Product already exists.")
                    
        st.write("---")
        st.subheader("📊 Saved Items Inventory Grid Control")
        
        search_item = st.text_input("🔍 Search Product by Name:", placeholder="Type product name to filter...")
        items_list = database.fetch_all_inventory()
        
        if items_list:
            if search_item:
                items_list = [i for i in items_list if search_item.lower() in i['item_name'].lower()]
                
            if not items_list:
                st.info("No matching products found.")
                
            for idx, item in enumerate(items_list):
                with st.container():
                    c1, c2, c3, c4, c5 = st.columns([2, 1, 1, 1, 2])
                    c1.markdown(f"📦 **{item['item_name']}** <small>({item['category']})</small>", unsafe_allow_html=True)
                    c2.text(f"Stock: {item['current_stock']}")
                    c3.text(f"Safety: {item['safety_stock']}")
                    
                    if c4.button("🗑️ Delete", key=f"del_item_{item['id']}_{idx}"):
                        database.delete_inventory_item(item['id'])
                        st.toast(f"{item['item_name']} deleted.")
                        st.rerun()
                        
                    with c5.expander("✏️ Edit Item Parameters"):
                        with st.form(f"edit_item_form_{item['id']}_{idx}"):
                            u_name = st.text_input("Product Name:", value=item['item_name'])
                            u_pack = st.text_input("Packing Details:", value=item['packing'])
                            u_stock = st.number_input("Current Stock Count:", value=item['current_stock'])
                            u_safety = st.number_input("Safety Alert Limit:", value=item['safety_stock'])
                            
                            if st.form_submit_button("Apply Modifications"):
                                database.update_inventory_item(item['id'], u_name, u_pack, item['category'], item['unit'], u_safety, u_stock)
                                st.success("Item Updated successfully!")
                                st.rerun()
                st.markdown("<hr style='margin:0.5em 0px; border-color:#eee;' />", unsafe_allow_html=True)
        else:
            st.info("No items in inventory database yet.")

    # ==========================================
    # 6. SYSTEM SETTINGS
    # ==========================================
    elif page == "⚙️ System Settings":
        st.subheader("⚙️ Security & Profile Settings")
        st.write("Aap yahan se dashboard ka login password change kar sakte hain.")
        
        with st.form("settings_form"):
            current_user = st.text_input("Username:", value=st.session_state.master_username)
            new_pass = st.text_input("Enter New Password:", type="password", placeholder="Type new secure password...")
            confirm_pass = st.text_input("Confirm New Password:", type="password", placeholder="Retype new password...")
            
            save_settings = st.form_submit_button("Update Credentials")
            
            if save_settings:
                if not new_pass:
                    st.error("Password field khali nahi chor sakte!")
                elif new_pass != confirm_pass:
                    st.error("❌ New Password aur Confirm Password aapas mein match nahi kar rahe!")
                else:
                    st.session_state.master_username = current_user
                    st.session_state.master_password = new_pass
                    st.success("🎉 Username aur Password kamyabi se badal diya gaya hai!")

    # ==========================================
    # 7. ABOUT DEVELOPER SCREEN
    # ==========================================
    elif page == "👤 About Developer":
        st.subheader("👤 Software Developer Profile")
        
        col_dev1, col_dev2 = st.columns([1, 2])
        
        with col_dev1:
            try:
                st.image("my_pic.png", caption="Nabeel Naeem", use_container_width=True)
            except Exception:
                st.markdown("""
                    <div style='background-color:#e8f5e9; padding:40px 20px; border-radius:12px; text-align:center; border: 2px dashed #2e7d32;'>
                        <h1 style='font-size:60px; margin:0;'>👨‍💻</h1>
                        <h3 style='margin:10px 0 0 0; color:#2e7d32;'>Nabeel Naeem</h3>
                    </div>
                """, unsafe_allow_html=True)
            
            st.write("")
            st.info("📬 **Contact Email:**\n\nnabeelnaeem.dev@gmail.com")
            
        with col_dev2:
            st.markdown("""
                <h2 style='color:#1e3d59; margin-top:0;'>Nabeel Naeem</h2>
                <p style='font-size:16px; font-weight:bold; color:#2e7d32; margin-top:-10px;'>
                    ICS Computer Science Student & Factory Operations Manager
                </p>
                <hr style='border-color:#e0e0e0; margin:10px 0 20px 0;'/>
                
                <h3>📝 Professional Summary</h3>
                <p style='line-height:1.6; text-align:justify;'>
                    I am a forward-thinking <b>Computer Science student</b> with deep interest in practical business automation, data architectures, and custom enterprise applications. Combining my technical studies with field experience as a <b>Factory Operations Manager</b>, I design and build highly efficient software solutions tailored specifically for modern industrial management.
                </p>
                <p style='line-height:1.6; text-align:justify;'>
                    This <b>Smart Factory OS</b> is engineered to eliminate manual logging errors, bridge communication gaps between backend order inventory streams and production floors, and enable real-time operational transparency from any remote device.
                </p>
                
                <h3>🛠️ Core Tech Stack & Skills</h3>
                <ul>
                    <li><b>Backend Infrastructure:</b> Python, Local SQLite Engine</li>
                    <li><b>Frontend Layout Framework:</b> Streamlit Reactive UI Architecture</li>
                    <li><b>Key Strengths:</b> Industrial Material Forecasting, Multi-Item Order Distribution Automation, Cloud Synced Relational Databases</li>
                </ul>
            """, unsafe_allow_html=True)

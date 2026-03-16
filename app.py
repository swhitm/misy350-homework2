import json
from pathlib import Path
from uuid import uuid4

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Smart Coffee Kiosk", page_icon="☕", layout="wide")

# -----------------------------
# File paths and default data
# -----------------------------
json_file = Path("inventory.json")

default_inventory = [
    {"id": 1, "name": "Espresso", "price": 2.50, "stock": 40},
    {"id": 2, "name": "Latte", "price": 4.25, "stock": 25},
    {"id": 3, "name": "Cold Brew", "price": 3.75, "stock": 30},
    {"id": 4, "name": "Mocha", "price": 4.50, "stock": 20},
    {"id": 5, "name": "Blueberry Muffin", "price": 2.95, "stock": 18},
]


# -----------------------------
# Helper functions
# -----------------------------
def load_inventory():
    if json_file.exists():
        with open(json_file, "r") as f:
            return json.load(f)
    else:
        with open(json_file, "w") as f:
            json.dump(default_inventory, f, indent=4)
        return default_inventory.copy()


def save_inventory(inventory):
    with open(json_file, "w") as f:
        json.dump(inventory, f, indent=4)


def find_item_by_name(inventory, item_name):
    for item in inventory:
        if item["name"] == item_name:
            return item
    return None


def find_item_by_id(inventory, item_id):
    for item in inventory:
        if item["id"] == item_id:
            return item
    return None


# -----------------------------
# Load data
# -----------------------------
inventory = load_inventory()

if "orders" not in st.session_state:
    st.session_state.orders = []

# -----------------------------
# Page Title
# -----------------------------
st.title("☕ Smart Coffee Kiosk UI")
st.caption("Track inventory, place customer orders, restock items, and manage cancellations.")

tabs = st.tabs(["Place Order", "View Inventory", "Restock", "Manage Orders"])

# =========================================================
# TAB 1: PLACE ORDER (CREATE)
# =========================================================
with tabs[0]:
    st.header("Place Order")

    if not inventory:
        st.warning("Inventory is empty.")
    else:
        with st.form("place_order_form"):
            item_names = [item["name"] for item in inventory]
            selected_item_name = st.selectbox("Select Item", item_names)

            selected_item = find_item_by_name(inventory, selected_item_name)

            col1, col2 = st.columns(2)
            with col1:
                quantity = st.number_input("Quantity", min_value=1, step=1, value=1)
            with col2:
                customer_name = st.text_input("Customer Name")

            submit_order = st.form_submit_button("Place Order")

        if submit_order:
            if not customer_name.strip():
                st.error("Please enter a customer name.")
            elif selected_item is None:
                st.error("Selected item not found.")
            elif selected_item["stock"] < quantity:
                st.error("Out of Stock")
            else:
                selected_item["stock"] -= quantity
                save_inventory(inventory)

                total_price = selected_item["price"] * quantity
                order = {
                    "order_id": str(uuid4())[:8].upper(),
                    "customer": customer_name.strip(),
                    "item": selected_item["name"],
                    "item_id": selected_item["id"],
                    "quantity": int(quantity),
                    "total": round(total_price, 2),
                    "status": "Placed",
                }

                st.session_state.orders.append(order)

                st.success("Order Placed Successfully!")

                with st.expander("View Receipt"):
                    st.write(f"**Order ID:** {order['order_id']}")
                    st.write(f"**Customer:** {order['customer']}")
                    st.write(f"**Item:** {order['item']}")
                    st.write(f"**Quantity:** {order['quantity']}")
                    st.write(f"**Total:** ${order['total']:.2f}")
                    st.write(f"**Status:** {order['status']}")

# =========================================================
# TAB 2: VIEW INVENTORY (READ)
# =========================================================
with tabs[1]:
    st.header("View & Search Inventory")

    search_term = st.text_input("Search items by name")

    total_stock = sum(item["stock"] for item in inventory)
    total_products = len(inventory)

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Items in Stock", total_stock)
    with col2:
        st.metric("Number of Products", total_products)

    filtered_inventory = [
        item for item in inventory
        if search_term.lower() in item["name"].lower()
    ]

    if filtered_inventory:
        df = pd.DataFrame(filtered_inventory)

        def highlight_low_stock(row):
            if row["stock"] < 10:
                return ["background-color: #ffcccc"] * len(row)
            return [""] * len(row)

        st.dataframe(
            df.style.apply(highlight_low_stock, axis=1),
            use_container_width=True
        )

        low_stock_items = [item["name"] for item in filtered_inventory if item["stock"] < 10]
        if low_stock_items:
            st.warning("Low stock items: " + ", ".join(low_stock_items))
    else:
        st.info("No matching inventory items found.")

# =========================================================
# TAB 3: RESTOCK (UPDATE)
# =========================================================
with tabs[2]:
    st.header("Restock Inventory")

    if not inventory:
        st.warning("Inventory is empty.")
    else:
        restock_item_name = st.selectbox(
            "Select item to restock",
            [item["name"] for item in inventory],
            key="restock_select"
        )

        restock_item = find_item_by_name(inventory, restock_item_name)

        if restock_item:
            st.write(f"**Current Stock:** {restock_item['stock']}")

            restock_mode = st.radio(
                "Choose update type",
                ["Add to current stock", "Set new stock total"]
            )

            stock_input = st.number_input("Enter stock amount", min_value=0, step=1, value=0)

            if st.button("Update Stock"):
                if restock_mode == "Add to current stock":
                    restock_item["stock"] += int(stock_input)
                else:
                    restock_item["stock"] = int(stock_input)

                save_inventory(inventory)
                st.success(f"{restock_item['name']} stock updated successfully!")

# =========================================================
# TAB 4: MANAGE ORDERS (DELETE/CANCEL)
# =========================================================
with tabs[3]:
    st.header("Manage Orders")

    active_orders = [order for order in st.session_state.orders if order["status"] == "Placed"]

    if active_orders:
        orders_df = pd.DataFrame(active_orders)
        st.dataframe(orders_df, use_container_width=True)

        selected_order_id = st.selectbox(
            "Select an order to cancel",
            [order["order_id"] for order in active_orders]
        )

        if st.button("Cancel Selected Order"):
            selected_order = None
            for order in st.session_state.orders:
                if order["order_id"] == selected_order_id:
                    selected_order = order
                    break

            if selected_order:
                item_to_refund = find_item_by_id(inventory, selected_order["item_id"])

                if item_to_refund:
                    item_to_refund["stock"] += selected_order["quantity"]

                selected_order["status"] = "Cancelled"
                save_inventory(inventory)

                st.success("Order Cancelled and Stock Refunded")
    else:
        st.info("No active orders to manage.")
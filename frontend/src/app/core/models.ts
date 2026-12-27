export interface User {
  id: string;
  name: string;
  email: string;
  phone: string;
  role: 'admin' | 'storekeeper' | 'customer';
  address: string;
  delivery_slot: 'Morning' | 'Evening';
  status: 'active' | 'inactive';
  wallet_balance: number;
  created_at: string;
}

export interface Product {
  id: string;
  name: string;
  category: string;
  unit_size: string;
  price: number;
  stock_qty: number;
  low_stock_threshold: number;
  expiry_date: string;
  description: string;
  image_url: string;
  status: 'In Stock' | 'Limited Stock' | 'Out of Stock';
  is_featured: boolean;
  is_liter_product: boolean;
  liter_equivalent: number;
}

export interface SubscriptionPlan {
  id: string;
  name: string;
  frequency: 'Daily' | 'Alternate-Day' | 'Weekly';
  description: string;
  discount_percent: number;
  monthly_price_estimate: number;
  highlights: string[];
  badge: string;
  is_active: boolean;
}

export interface OrderItem {
  product_id: string;
  name: string;
  category: string;
  unit_size: string;
  unit_price: number;
  qty: number;
  line_total: number;
}

export interface Order {
  id: string;
  order_number: string;
  customer_id: string;
  customer_name: string;
  customer_phone: string;
  delivery_address: string;
  items: OrderItem[];
  order_type: 'one_time' | 'subscription';
  delivery_slot: 'Morning' | 'Evening';
  subtotal: number;
  discount_amount: number;
  total_amount: number;
  payment_method: string;
  payment_status: 'Paid' | 'Unpaid';
  payment_reference?: string;
  status: 'Pending' | 'Packed' | 'Out for Delivery' | 'Delivered' | 'Cancelled';
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface Subscription {
  id: string;
  customer_id: string;
  customer_name: string;
  product_id: string;
  product_name: string;
  unit_size: string;
  unit_price: number;
  qty: number;
  frequency: 'Daily' | 'Alternate-Day' | 'Weekly';
  delivery_slot: 'Morning' | 'Evening';
  plan_name: string;
  discount_percent: number;
  status: 'active' | 'paused' | 'cancelled';
  start_date: string;
  created_at: string;
}

export interface MilkLog {
  id: string;
  date: string;
  session: 'Morning' | 'Evening';
  raw_milk_liters: number;
  fat_percent: number;
  byproducts_made: {
    curd_kg: number;
    paneer_kg: number;
    ghee_l: number;
    butter_kg: number;
    buttermilk_l: number;
  };
  notes: string;
  logged_by: string;
  created_at: string;
}

export interface WastageLog {
  id: string;
  product_id: string;
  product_name: string;
  unit_size: string;
  qty: number;
  reason: string;
  date: string;
  notes: string;
  logged_by: string;
  created_at: string;
}

export interface ActivityLog {
  id: string;
  actor_name: string;
  actor_role: string;
  action: string;
  details: string;
  category: string;
  created_at: string;
}

export interface AppNotification {
  id: string;
  user_id: string;
  title: string;
  message: string;
  type: string;
  order_number: string;
  is_read: boolean;
  created_at: string;
}

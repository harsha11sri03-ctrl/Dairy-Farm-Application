import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { API_BASE } from './auth.service';
import {
  ActivityLog,
  AppNotification,
  MilkLog,
  Order,
  Product,
  Subscription,
  SubscriptionPlan,
  User,
  WastageLog,
} from './models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  constructor(private http: HttpClient) {}

  // Public
  getPublicCatalog(category?: string, search?: string): Observable<{ products: Product[]; categories: string[] }> {
    let params = new HttpParams();
    if (category && category !== 'All') params = params.set('category', category);
    if (search) params = params.set('search', search);
    return this.http.get<{ products: Product[]; categories: string[] }>(`${API_BASE}/public/catalog`, { params });
  }

  getPublicPlans(): Observable<{ plans: SubscriptionPlan[] }> {
    return this.http.get<{ plans: SubscriptionPlan[] }>(`${API_BASE}/public/plans`);
  }

  getFarmInfo(): Observable<any> {
    return this.http.get<any>(`${API_BASE}/public/farm-info`);
  }

  // Products
  getProducts(category?: string, search?: string): Observable<{ products: Product[]; categories: string[] }> {
    let params = new HttpParams();
    if (category && category !== 'All') params = params.set('category', category);
    if (search) params = params.set('search', search);
    return this.http.get<{ products: Product[]; categories: string[] }>(`${API_BASE}/products`, { params });
  }

  createProduct(payload: any): Observable<Product> {
    return this.http.post<Product>(`${API_BASE}/products`, payload);
  }

  updateProduct(id: string, payload: any): Observable<Product> {
    return this.http.put<Product>(`${API_BASE}/products/${id}`, payload);
  }

  updateStock(id: string, payload: { stock_qty: number; expiry_date?: string; low_stock_threshold?: number }): Observable<Product> {
    return this.http.patch<Product>(`${API_BASE}/products/${id}/stock`, payload);
  }

  deleteProduct(id: string): Observable<any> {
    return this.http.delete(`${API_BASE}/products/${id}`);
  }

  // Plans
  getPlans(includeInactive = false): Observable<{ plans: SubscriptionPlan[] }> {
    return this.http.get<{ plans: SubscriptionPlan[] }>(`${API_BASE}/plans?include_inactive=${includeInactive}`);
  }

  createPlan(payload: any): Observable<SubscriptionPlan> {
    return this.http.post<SubscriptionPlan>(`${API_BASE}/plans`, payload);
  }

  updatePlan(id: string, payload: any): Observable<SubscriptionPlan> {
    return this.http.put<SubscriptionPlan>(`${API_BASE}/plans/${id}`, payload);
  }

  deletePlan(id: string): Observable<any> {
    return this.http.delete(`${API_BASE}/plans/${id}`);
  }

  // Orders
  getOrders(statusFilter?: string, slot?: string): Observable<{ orders: Order[] }> {
    let params = new HttpParams();
    if (statusFilter && statusFilter !== 'All') params = params.set('status_filter', statusFilter);
    if (slot && slot !== 'All') params = params.set('slot', slot);
    return this.http.get<{ orders: Order[] }>(`${API_BASE}/orders`, { params });
  }

  createOrder(payload: any): Observable<Order> {
    return this.http.post<Order>(`${API_BASE}/orders`, payload);
  }

  updateOrderStatus(id: string, status: string): Observable<Order> {
    return this.http.patch<Order>(`${API_BASE}/orders/${id}/status`, { status });
  }

  markOrderPaid(
    id: string,
    payload: { payment_method?: 'UPI / Online' | 'Wallet' | 'Cash on Delivery' | 'Monthly Bill'; payment_reference?: string } = {}
  ): Observable<Order> {
    return this.http.patch<Order>(`${API_BASE}/orders/${id}/pay`, payload);
  }

  cancelOrder(id: string): Observable<Order> {
    return this.http.post<Order>(`${API_BASE}/orders/${id}/cancel`, {});
  }

  // Notifications
  getNotifications(): Observable<{ notifications: AppNotification[]; unread_count: number }> {
    return this.http.get<{ notifications: AppNotification[]; unread_count: number }>(`${API_BASE}/notifications`);
  }

  markNotificationRead(id: string): Observable<{ ok: boolean; unread_count: number }> {
    return this.http.patch<{ ok: boolean; unread_count: number }>(`${API_BASE}/notifications/${id}/read`, {});
  }

  markAllNotificationsRead(): Observable<{ ok: boolean; unread_count: number }> {
    return this.http.patch<{ ok: boolean; unread_count: number }>(`${API_BASE}/notifications/read-all`, {});
  }

  getDailyDeliveryList(): Observable<{ date: string; morning_slot: Order[]; evening_slot: Order[]; total_orders: number }> {
    return this.http.get<any>(`${API_BASE}/orders/delivery-list/daily`);
  }

  // UPI Payment Sessions & Auto-Verification
  initiateUpiPayment(payload: {
    mode: 'single_order' | 'all_dues' | 'cart_checkout' | 'wallet_topup';
    amount: number;
    note: string;
    order_ids: string[];
  }): Observable<any> {
    return this.http.post<any>(`${API_BASE}/payments/initiate`, payload);
  }

  topupWallet(payload: { amount: number; payment_reference?: string }): Observable<{
    ok: boolean;
    added_amount: number;
    wallet_balance: number;
    payment_reference: string;
  }> {
    return this.http.post<any>(`${API_BASE}/payments/wallet/topup`, payload);
  }

  getPaymentStatus(sessionId: string): Observable<{
    session_id: string;
    status: 'pending' | 'paid' | 'failed' | 'expired';
    amount: number;
    utr: string;
    verified_by: string;
    paid_at?: string;
    expires_at?: string;
  }> {
    return this.http.get<any>(`${API_BASE}/payments/status/${sessionId}`);
  }

  simulatePaymentWebhook(sessionId: string): Observable<{ ok: boolean; session_id: string; status: string; utr: string }> {
    return this.http.post<any>(`${API_BASE}/payments/simulate-webhook/${sessionId}`, {});
  }

  // Subscriptions
  getSubscriptions(): Observable<{ subscriptions: Subscription[] }> {
    return this.http.get<{ subscriptions: Subscription[] }>(`${API_BASE}/subscriptions`);
  }

  createSubscription(payload: any): Observable<Subscription> {
    return this.http.post<Subscription>(`${API_BASE}/subscriptions`, payload);
  }

  updateSubscription(id: string, payload: any): Observable<Subscription> {
    return this.http.put<Subscription>(`${API_BASE}/subscriptions/${id}`, payload);
  }

  toggleSubscription(id: string, status: 'active' | 'paused'): Observable<Subscription> {
    return this.http.patch<Subscription>(`${API_BASE}/subscriptions/${id}/toggle`, { status });
  }

  deleteSubscription(id: string): Observable<any> {
    return this.http.delete(`${API_BASE}/subscriptions/${id}`);
  }

  // Milk logs
  getMilkLogs(): Observable<{ logs: MilkLog[] }> {
    return this.http.get<{ logs: MilkLog[] }>(`${API_BASE}/milk-logs`);
  }

  createMilkLog(payload: any): Observable<MilkLog> {
    return this.http.post<MilkLog>(`${API_BASE}/milk-logs`, payload);
  }

  deleteMilkLog(id: string): Observable<any> {
    return this.http.delete(`${API_BASE}/milk-logs/${id}`);
  }

  // Wastage logs
  getWastageLogs(): Observable<{ logs: WastageLog[] }> {
    return this.http.get<{ logs: WastageLog[] }>(`${API_BASE}/wastage-logs`);
  }

  createWastageLog(payload: any): Observable<{ log: WastageLog; updated_stock_qty: number; updated_status: string }> {
    return this.http.post<any>(`${API_BASE}/wastage-logs`, payload);
  }

  // Users (Admin)
  getUsers(role?: string): Observable<{ users: User[] }> {
    const q = role && role !== 'all' ? `?role=${role}` : '';
    return this.http.get<{ users: User[] }>(`${API_BASE}/users${q}`);
  }

  createStorekeeper(payload: any): Observable<User> {
    return this.http.post<User>(`${API_BASE}/users/storekeeper`, payload);
  }

  updateUserStatus(id: string, status: 'active' | 'inactive'): Observable<User> {
    return this.http.patch<User>(`${API_BASE}/users/${id}/status`, { status });
  }

  deleteUser(id: string): Observable<any> {
    return this.http.delete(`${API_BASE}/users/${id}`);
  }

  getActivityLogs(): Observable<{ logs: ActivityLog[] }> {
    return this.http.get<{ logs: ActivityLog[] }>(`${API_BASE}/users/activity-logs`);
  }

  // Analytics
  getAdminOverview(): Observable<any> {
    return this.http.get<any>(`${API_BASE}/analytics/admin-overview`);
  }

  getStorekeeperOverview(): Observable<any> {
    return this.http.get<any>(`${API_BASE}/analytics/storekeeper-overview`);
  }

  getCustomerBilling(): Observable<any> {
    return this.http.get<any>(`${API_BASE}/analytics/customer-billing`);
  }

  getAdminReports(): Observable<any> {
    return this.http.get<any>(`${API_BASE}/analytics/reports`);
  }
}

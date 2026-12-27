import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { MilkLog, Order, Product, WastageLog } from '../../core/models';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { LanguageSwitcherComponent } from '../../shared/language-switcher.component';

@Component({
  selector: 'app-storekeeper-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslatePipe, LanguageSwitcherComponent],
  templateUrl: './storekeeper-dashboard.component.html',
  styleUrls: ['./storekeeper-dashboard.component.scss'],
})
export class StorekeeperDashboardComponent implements OnInit {
  activeTab = signal<'inventory' | 'milk' | 'orders' | 'wastage'>('inventory');
  overview = signal<any>({
    today_milk_liters: 0,
    morning_milk_liters: 0,
    evening_milk_liters: 0,
    pending_orders: 0,
    packed_orders: 0,
    out_for_delivery: 0,
    low_stock_count: 0,
    expiring_soon_count: 0,
    today_wastage_units: 0,
    low_stock_items: [],
    expiring_soon_items: [],
  });

  products = signal<Product[]>([]);
  milkLogs = signal<MilkLog[]>([]);
  orders = signal<Order[]>([]);
  wastageLogs = signal<WastageLog[]>([]);
  deliveryList = signal<{ date: string; morning_slot: Order[]; evening_slot: Order[]; total_orders: number } | null>(null);
  deliveryListOpen = signal(false);

  // Stock Edit Modal
  editingProduct = signal<Product | null>(null);
  stockEdit = { stock_qty: 0, expiry_date: '', low_stock_threshold: 15 };

  // Order filter
  orderStatusFilter = signal('All');

  // Milk log form
  milkForm = {
    date: new Date().toISOString().slice(0, 10),
    session: 'Morning' as 'Morning' | 'Evening',
    raw_milk_liters: 180,
    fat_percent: 4.5,
    byproducts_made: { curd_kg: 18, paneer_kg: 6, ghee_l: 2, butter_kg: 3, buttermilk_l: 12 },
    notes: '',
  };

  // Wastage form
  wastageForm = {
    product_id: '',
    qty: 1,
    reason: 'Expired',
    date: new Date().toISOString().slice(0, 10),
    notes: '',
  };

  message = signal('');
  errorMsg = signal('');

  constructor(private api: ApiService, public auth: AuthService) {}

  ngOnInit(): void {
    this.loadAll();
  }

  loadAll(): void {
    this.api.getStorekeeperOverview().subscribe({ next: (res) => this.overview.set(res) });
    this.api.getProducts().subscribe({
      next: (res) => {
        this.products.set(res.products);
        if (!this.wastageForm.product_id && res.products.length > 0) {
          this.wastageForm.product_id = res.products[0].id;
        }
      },
    });
    this.api.getMilkLogs().subscribe({ next: (res) => this.milkLogs.set(res.logs) });
    this.api.getOrders(this.orderStatusFilter()).subscribe({ next: (res) => this.orders.set(res.orders) });
    this.api.getWastageLogs().subscribe({ next: (res) => this.wastageLogs.set(res.logs) });
  }

  toast(msg: string, isError = false): void {
    if (isError) {
      this.errorMsg.set(msg);
      this.message.set('');
    } else {
      this.message.set(msg);
      this.errorMsg.set('');
    }
    setTimeout(() => {
      this.message.set('');
      this.errorMsg.set('');
    }, 4500);
  }

  // Inventory
  openStockModal(p: Product): void {
    this.editingProduct.set(p);
    this.stockEdit = {
      stock_qty: p.stock_qty,
      expiry_date: p.expiry_date,
      low_stock_threshold: p.low_stock_threshold,
    };
  }

  saveStock(): void {
    const p = this.editingProduct();
    if (!p) return;
    this.api.updateStock(p.id, this.stockEdit).subscribe({
      next: () => {
        this.editingProduct.set(null);
        this.toast(`Updated stock for ${p.name} (${p.unit_size}).`);
        this.loadAll();
      },
      error: (err) => this.toast(err?.error?.detail || 'Failed to update stock.', true),
    });
  }

  // Milk Log
  submitMilkLog(): void {
    this.api.createMilkLog(this.milkForm).subscribe({
      next: () => {
        this.toast(`Logged ${this.milkForm.raw_milk_liters} L (${this.milkForm.session}) collection.`);
        this.milkForm.notes = '';
        this.loadAll();
      },
      error: (err) => this.toast(err?.error?.detail || 'Could not save milk log.', true),
    });
  }

  // Orders
  filterOrders(status: string): void {
    this.orderStatusFilter.set(status);
    this.api.getOrders(status).subscribe({ next: (res) => this.orders.set(res.orders) });
  }

  setOrderStatus(order: Order, nextStatus: string): void {
    this.api.updateOrderStatus(order.id, nextStatus).subscribe({
      next: () => {
        this.toast(`Order ${order.order_number} marked as ${nextStatus}.`);
        this.loadAll();
      },
      error: (err) => this.toast(err?.error?.detail || 'Status update failed.', true),
    });
  }

  openDailyDeliveryList(): void {
    this.api.getDailyDeliveryList().subscribe({
      next: (res) => {
        this.deliveryList.set(res);
        this.deliveryListOpen.set(true);
      },
    });
  }

  printDeliveryList(): void {
    window.print();
  }

  // Wastage
  submitWastage(): void {
    if (!this.wastageForm.product_id || this.wastageForm.qty <= 0) return;
    this.api.createWastageLog(this.wastageForm).subscribe({
      next: (res) => {
        this.toast(`Wastage recorded. Real-time stock adjusted to ${res.updated_stock_qty} units.`);
        this.wastageForm.notes = '';
        this.wastageForm.qty = 1;
        this.loadAll();
      },
      error: (err) => this.toast(err?.error?.detail || 'Could not record wastage.', true),
    });
  }

  getStockClass(status: string): string {
    if (status === 'In Stock') return 'badge badge-in-stock';
    if (status === 'Limited Stock') return 'badge badge-limited';
    return 'badge badge-out';
  }

  getOrderBadgeClass(status: string): string {
    if (status === 'Delivered') return 'badge badge-success';
    if (status === 'Out for Delivery') return 'badge badge-info';
    if (status === 'Packed') return 'badge badge-warning';
    if (status === 'Cancelled') return 'badge badge-danger';
    return 'badge badge-neutral';
  }

  getInitials(name: string): string {
    return name.split(' ').map((n) => n[0]).join('').slice(0, 2).toUpperCase();
  }
}

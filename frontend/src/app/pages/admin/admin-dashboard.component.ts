import {
  AfterViewInit,
  Component,
  ElementRef,
  OnDestroy,
  OnInit,
  ViewChild,
  signal,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import {
  ArcElement,
  BarController,
  BarElement,
  CategoryScale,
  Chart,
  DoughnutController,
  Filler,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js';
import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { ActivityLog, Product, SubscriptionPlan, User } from '../../core/models';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { LanguageSwitcherComponent } from '../../shared/language-switcher.component';

Chart.register(
  LineController,
  LineElement,
  PointElement,
  BarController,
  BarElement,
  DoughnutController,
  ArcElement,
  CategoryScale,
  LinearScale,
  Filler,
  Tooltip,
  Legend
);

@Component({
  selector: 'app-admin-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslatePipe, LanguageSwitcherComponent],
  templateUrl: './admin-dashboard.component.html',
  styleUrls: ['./admin-dashboard.component.scss'],
})
export class AdminDashboardComponent implements OnInit, AfterViewInit, OnDestroy {
  @ViewChild('revenueChart') revenueCanvas?: ElementRef<HTMLCanvasElement>;
  @ViewChild('categoryChart') categoryCanvas?: ElementRef<HTMLCanvasElement>;

  private revenueChartInstance?: Chart;
  private categoryChartInstance?: Chart;

  activeTab = signal<'overview' | 'products' | 'users' | 'reports'>('overview');

  overview = signal<any>({
    kpis: {
      daily_revenue: 0,
      monthly_revenue: 0,
      total_revenue: 0,
      active_customers: 0,
      active_storekeepers: 0,
      active_subscriptions: 0,
      total_liters_sold: 0,
      pending_orders: 0,
      low_stock_alerts: 0,
      unpaid_dues: 0,
    },
    charts: {
      labels: [],
      daily_revenue: [],
      milk_collected_liters: [],
      category_labels: [],
      category_revenue: [],
    },
    low_stock_products: [],
    recent_activity: [],
  });

  products = signal<Product[]>([]);
  plans = signal<SubscriptionPlan[]>([]);
  users = signal<User[]>([]);
  activityLogs = signal<ActivityLog[]>([]);
  reports = signal<any>({ daily_sales: [], unpaid_customer_dues: [], stock_movements: [] });

  // Product Modal
  productModalOpen = signal(false);
  editingProductId = signal<string | null>(null);
  productForm: any = this.emptyProductForm();

  // Plan Modal
  planModalOpen = signal(false);
  planForm: any = {
    name: '',
    frequency: 'Daily',
    description: '',
    discount_percent: 10,
    monthly_price_estimate: 1800,
    highlightsText: 'Morning doorstep delivery\nPause or resume anytime\nZero plastic glass bottles',
    badge: 'Value',
  };

  // Storekeeper Modal
  skModalOpen = signal(false);
  skForm = { name: '', email: '', phone: '', password: '', address: 'PureMeadow Farm HQ' };

  roleFilter = signal<'all' | 'storekeeper' | 'customer' | 'admin'>('all');
  message = signal('');
  errorMsg = signal('');

  constructor(private api: ApiService, public auth: AuthService) {}

  ngOnInit(): void {
    this.loadAll();
  }

  ngAfterViewInit(): void {
    setTimeout(() => this.renderCharts(), 250);
  }

  ngOnDestroy(): void {
    this.destroyCharts();
  }

  private emptyProductForm() {
    return {
      name: '',
      category: 'Cow Milk',
      unit_size: '1L',
      price: 70,
      stock_qty: 50,
      low_stock_threshold: 15,
      expiry_date: new Date(Date.now() + 3 * 86400000).toISOString().slice(0, 10),
      description: '',
      is_liter_product: true,
      liter_equivalent: 1.0,
    };
  }

  switchTab(tab: 'overview' | 'products' | 'users' | 'reports'): void {
    this.activeTab.set(tab);
    if (tab === 'overview') {
      setTimeout(() => this.renderCharts(), 80);
    }
  }

  loadAll(): void {
    this.api.getAdminOverview().subscribe({
      next: (res) => {
        this.overview.set(res);
        if (this.activeTab() === 'overview') {
          setTimeout(() => this.renderCharts(), 80);
        }
      },
    });
    this.api.getProducts().subscribe({ next: (res) => this.products.set(res.products) });
    this.api.getPlans(true).subscribe({ next: (res) => this.plans.set(res.plans) });
    this.api.getUsers(this.roleFilter()).subscribe({ next: (res) => this.users.set(res.users) });
    this.api.getActivityLogs().subscribe({ next: (res) => this.activityLogs.set(res.logs) });
    this.api.getAdminReports().subscribe({ next: (res) => this.reports.set(res) });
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

  private destroyCharts(): void {
    this.revenueChartInstance?.destroy();
    this.categoryChartInstance?.destroy();
  }

  private renderCharts(): void {
    const chartData = this.overview().charts;
    if (!chartData || !chartData.labels?.length) return;

    if (this.revenueCanvas?.nativeElement) {
      this.revenueChartInstance?.destroy();
      this.revenueChartInstance = new Chart(this.revenueCanvas.nativeElement, {
        type: 'bar',
        data: {
          labels: chartData.labels,
          datasets: [
            {
              label: 'Daily Revenue (₹)',
              data: chartData.daily_revenue,
              backgroundColor: 'rgba(14, 165, 233, 0.78)',
              borderRadius: 8,
              yAxisID: 'y',
            },
            {
              type: 'line',
              label: 'Raw Milk Collected (L)',
              data: chartData.milk_collected_liters,
              borderColor: '#10b981',
              backgroundColor: 'rgba(16, 185, 129, 0.14)',
              fill: true,
              tension: 0.35,
              pointRadius: 4,
              yAxisID: 'y1',
            } as any,
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: 'top' } },
          scales: {
            y: { beginAtZero: true, title: { display: true, text: 'Revenue (₹)' } },
            y1: {
              beginAtZero: true,
              position: 'right',
              grid: { drawOnChartArea: false },
              title: { display: true, text: 'Milk (L)' },
            },
          },
        },
      });
    }

    if (this.categoryCanvas?.nativeElement && chartData.category_labels?.length) {
      this.categoryChartInstance?.destroy();
      this.categoryChartInstance = new Chart(this.categoryCanvas.nativeElement, {
        type: 'doughnut',
        data: {
          labels: chartData.category_labels,
          datasets: [
            {
              data: chartData.category_revenue,
              backgroundColor: [
                '#0ea5e9',
                '#10b981',
                '#38bdf8',
                '#f59e0b',
                '#6ee7b7',
                '#0284c7',
                '#94a3b8',
              ],
              borderWidth: 2,
              borderColor: '#ffffff',
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: '62%',
          plugins: { legend: { position: 'bottom' } },
        },
      });
    }
  }

  // Products CRUD
  openAddProduct(): void {
    this.editingProductId.set(null);
    this.productForm = this.emptyProductForm();
    this.productModalOpen.set(true);
  }

  openEditProduct(p: Product): void {
    this.editingProductId.set(p.id);
    this.productForm = {
      name: p.name,
      category: p.category,
      unit_size: p.unit_size,
      price: p.price,
      stock_qty: p.stock_qty,
      low_stock_threshold: p.low_stock_threshold,
      expiry_date: p.expiry_date,
      description: p.description,
      is_liter_product: p.is_liter_product,
      liter_equivalent: p.liter_equivalent,
    };
    this.productModalOpen.set(true);
  }

  saveProduct(): void {
    const id = this.editingProductId();
    const req = id
      ? this.api.updateProduct(id, this.productForm)
      : this.api.createProduct(this.productForm);
    req.subscribe({
      next: () => {
        this.productModalOpen.set(false);
        this.toast(id ? 'Product updated.' : 'Product added to catalog.');
        this.loadAll();
      },
      error: (err) => this.toast(err?.error?.detail || 'Failed to save product.', true),
    });
  }

  deleteProduct(p: Product): void {
    if (!confirm(`Delete ${p.name} (${p.unit_size})?`)) return;
    this.api.deleteProduct(p.id).subscribe({
      next: () => {
        this.toast('Product removed.');
        this.loadAll();
      },
    });
  }

  // Plans CRUD
  savePlan(): void {
    const payload = {
      name: this.planForm.name,
      frequency: this.planForm.frequency,
      description: this.planForm.description,
      discount_percent: Number(this.planForm.discount_percent),
      monthly_price_estimate: Number(this.planForm.monthly_price_estimate),
      highlights: this.planForm.highlightsText.split('\n').map((s: string) => s.trim()).filter(Boolean),
      badge: this.planForm.badge,
      is_active: true,
    };
    this.api.createPlan(payload).subscribe({
      next: () => {
        this.planModalOpen.set(false);
        this.toast('Subscription plan created!');
        this.loadAll();
      },
      error: (err) => this.toast(err?.error?.detail || 'Failed to save plan.', true),
    });
  }

  deletePlan(plan: SubscriptionPlan): void {
    if (!confirm(`Delete plan "${plan.name}"?`)) return;
    this.api.deletePlan(plan.id).subscribe({
      next: () => {
        this.toast('Plan removed.');
        this.loadAll();
      },
    });
  }

  // Users CRUD
  filterUsers(role: 'all' | 'storekeeper' | 'customer' | 'admin'): void {
    this.roleFilter.set(role);
    this.api.getUsers(role).subscribe({ next: (res) => this.users.set(res.users) });
  }

  createStorekeeper(): void {
    this.api.createStorekeeper(this.skForm).subscribe({
      next: () => {
        this.skModalOpen.set(false);
        this.skForm = { name: '', email: '', phone: '', password: '', address: 'PureMeadow Farm HQ' };
        this.toast('Storekeeper account created!');
        this.loadAll();
      },
      error: (err) => this.toast(err?.error?.detail || 'Could not create storekeeper.', true),
    });
  }

  toggleUserStatus(u: User): void {
    const next = u.status === 'active' ? 'inactive' : 'active';
    this.api.updateUserStatus(u.id, next).subscribe({
      next: () => {
        this.toast(`${u.name} marked ${next}.`);
        this.loadAll();
      },
      error: (err) => this.toast(err?.error?.detail || 'Action failed.', true),
    });
  }

  settleDueOrder(orderIds: string[]): void {
    if (!orderIds.length) return;
    Promise.all(orderIds.map((id) => this.api.markOrderPaid(id).toPromise())).then(() => {
      this.toast('All unpaid orders for customer marked Paid.');
      this.loadAll();
    });
  }

  exportSalesCsv(): void {
    const rows = this.reports().daily_sales || [];
    const header = 'Date,Orders,Revenue,Paid,Unpaid\n';
    const body = rows.map((r: any) => `${r.date},${r.orders},${r.revenue},${r.paid},${r.unpaid}`).join('\n');
    const blob = new Blob([header + body], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `puremeadow-sales-report.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  getStockClass(status: string): string {
    if (status === 'In Stock') return 'badge badge-in-stock';
    if (status === 'Limited Stock') return 'badge badge-limited';
    return 'badge badge-out';
  }

  getInitials(name: string): string {
    return name.split(' ').map((n) => n[0]).join('').slice(0, 2).toUpperCase();
  }
}

import { Component, OnDestroy, OnInit, computed, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import QRCode from 'qrcode';
import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { AppNotification, Order, Product, Subscription, SubscriptionPlan } from '../../core/models';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { LanguageSwitcherComponent } from '../../shared/language-switcher.component';

interface CartEntry {
  product: Product;
  qty: number;
}

interface UpiModalState {
  mode: 'single_order' | 'all_dues' | 'cart_checkout' | 'wallet_topup';
  title: string;
  subtitle: string;
  amount: number;
  note: string;
  orders: Order[];
}

@Component({
  selector: 'app-customer-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslatePipe, LanguageSwitcherComponent],
  templateUrl: './customer-dashboard.component.html',
  styleUrls: ['./customer-dashboard.component.scss'],
})
export class CustomerDashboardComponent implements OnInit, OnDestroy {
  activeTab = signal<'shop' | 'subscriptions' | 'orders' | 'billing'>('shop');
  products = signal<Product[]>([]);
  categories = signal<string[]>(['All']);
  plans = signal<SubscriptionPlan[]>([]);
  orders = signal<Order[]>([]);
  subscriptions = signal<Subscription[]>([]);
  billing = signal<any>({
    monthly_total: 0,
    total_paid: 0,
    pending_dues: 0,
    wallet_balance: 0,
    active_subscriptions: 0,
    total_orders: 0,
    unpaid_orders: [],
    recent_invoices: [],
  });

  // Filters
  selectedCategory = signal('All');
  searchQuery = signal('');

  // Cart & Checkout
  cart = signal<CartEntry[]>([]);
  cartOpen = signal(false);
  orderType: 'one_time' | 'subscription' = 'one_time';
  checkoutSlot: 'Morning' | 'Evening' = 'Morning';
  checkoutPayment: 'Monthly Bill' | 'Wallet' | 'UPI / Online' | 'Cash on Delivery' = 'Monthly Bill';
  checkoutNotes = '';
  checkoutAddress = '';

  // Subscription Modal
  subModalProduct = signal<Product | null>(null);
  subQty = 1;
  subFreq: 'Daily' | 'Alternate-Day' | 'Weekly' = 'Daily';
  subSlot: 'Morning' | 'Evening' = 'Morning';

  // Invoice Modal
  invoiceOrder = signal<Order | null>(null);

  // Wallet Top-Up Modal
  walletModalOpen = signal(false);
  walletTopupAmount = 500;
  readonly walletPresets = [250, 500, 1000, 2000];

  // UPI QR Payment Modal
  upiConfig = signal({ upi_id: 'puremeadow@upi', merchant_name: 'PureMeadow Dairy Farm' });
  upiModal = signal<UpiModalState | null>(null);
  upiQrDataUrl = signal<string>('');
  upiDeepLink = signal<string>('');
  upiSessionId = signal<string>('');
  upiPaymentStatus = signal<'pending' | 'paid' | 'failed' | 'expired'>('pending');
  upiVerifiedUtr = signal<string>('');
  upiVerifiedBy = signal<string>('');
  upiSimulationEnabled = signal<boolean>(true);
  upiRefInput = '';
  upiCopied = signal(false);
  private upiPollTimer: any = null;
  private toastTimer: any = null;

  // Floating Toast
  floatingToast = signal<{ text: string; type: 'success' | 'error'; showCartBtn?: boolean } | null>(null);

  // Customer Notifications (E-commerce style live updates)
  notifications = signal<AppNotification[]>([]);
  unreadNotifCount = signal<number>(0);
  notifOpen = signal<boolean>(false);
  private notifPollTimer: any = null;
  private lastKnownNotifIds = new Set<string>();
  private notifInitialized = false;

  // Address / Schedule Profile Form
  profileForm = {
    phone: '',
    address: '',
    delivery_slot: 'Morning' as 'Morning' | 'Evening',
  };

  message = signal('');
  errorMsg = signal('');
  busy = signal(false);

  filteredProducts = computed(() => {
    const cat = this.selectedCategory();
    const q = this.searchQuery().trim().toLowerCase();
    return this.products().filter((p) => {
      const catOk = cat === 'All' || p.category === cat;
      const qOk =
        !q ||
        p.name.toLowerCase().includes(q) ||
        p.category.toLowerCase().includes(q) ||
        p.unit_size.toLowerCase().includes(q);
      return catOk && qOk;
    });
  });

  cartCount = computed(() => this.cart().reduce((sum, i) => sum + i.qty, 0));
  cartSubtotal = computed(() => this.cart().reduce((sum, i) => sum + i.product.price * i.qty, 0));

  readonly trackingSteps = ['Pending', 'Packed', 'Out for Delivery', 'Delivered'];

  constructor(private api: ApiService, public auth: AuthService) {}

  ngOnInit(): void {
    const user = this.auth.currentUser();
    if (user) {
      this.profileForm = {
        phone: user.phone,
        address: user.address,
        delivery_slot: user.delivery_slot || 'Morning',
      };
      this.checkoutSlot = user.delivery_slot || 'Morning';
      this.checkoutAddress = user.address || '';
      this.subSlot = user.delivery_slot || 'Morning';
    }
    this.loadAll();
    this.startNotificationPolling();
  }

  loadAll(): void {
    this.auth.refreshMe().subscribe({
      next: (u) => {
        this.profileForm = { phone: u.phone, address: u.address, delivery_slot: u.delivery_slot || 'Morning' };
        if (!this.checkoutAddress) this.checkoutAddress = u.address;
      },
    });
    this.api.getProducts().subscribe({
      next: (res) => {
        this.products.set(res.products);
        this.categories.set(['All', ...res.categories]);
      },
    });
    this.api.getPlans().subscribe({ next: (res) => this.plans.set(res.plans) });
    this.api.getOrders().subscribe({ next: (res) => this.orders.set(res.orders) });
    this.api.getSubscriptions().subscribe({ next: (res) => this.subscriptions.set(res.subscriptions) });
    this.api.getCustomerBilling().subscribe({ next: (res) => this.billing.set(res) });
    this.api.getFarmInfo().subscribe({
      next: (info) => {
        if (info?.upi_payment?.upi_id) {
          this.upiConfig.set(info.upi_payment);
        }
      },
    });
    this.loadNotifications(false);
  }

  private startNotificationPolling(): void {
    if (this.notifPollTimer) clearInterval(this.notifPollTimer);
    this.notifPollTimer = setInterval(() => this.loadNotifications(true), 10000);
  }

  loadNotifications(showToastForNew = false): void {
    this.api.getNotifications().subscribe({
      next: (res) => {
        this.notifications.set(res.notifications);
        this.unreadNotifCount.set(res.unread_count);

        if (this.notifInitialized && showToastForNew) {
          const newestUnread = res.notifications.find(
            (n) => !n.is_read && !this.lastKnownNotifIds.has(n.id)
          );
          if (newestUnread) {
            this.toast(`${newestUnread.title} — ${newestUnread.message}`);
            // Also refresh orders list so live tracking stepper updates automatically!
            this.api.getOrders().subscribe({ next: (o) => this.orders.set(o.orders) });
          }
        }
        res.notifications.forEach((n) => this.lastKnownNotifIds.add(n.id));
        this.notifInitialized = true;
      },
    });
  }

  toggleNotifPanel(): void {
    this.notifOpen.set(!this.notifOpen());
    if (this.notifOpen()) {
      this.loadNotifications(false);
    }
  }

  readNotification(n: AppNotification): void {
    if (!n.is_read) {
      this.api.markNotificationRead(n.id).subscribe({
        next: (res) => {
          this.unreadNotifCount.set(res.unread_count);
          this.notifications.set(
            this.notifications().map((item) => (item.id === n.id ? { ...item, is_read: true } : item))
          );
        },
      });
    }
    if (n.order_number) {
      this.activeTab.set('orders');
      this.notifOpen.set(false);
    }
  }

  markAllRead(): void {
    this.api.markAllNotificationsRead().subscribe({
      next: () => {
        this.unreadNotifCount.set(0);
        this.notifications.set(this.notifications().map((n) => ({ ...n, is_read: true })));
      },
    });
  }

  cancelOrder(order: Order): void {
    if (order.status !== 'Pending') {
      this.toast('Orders can only be cancelled before they are packed.', true);
      return;
    }
    const refundHint =
      order.payment_status === 'Paid'
        ? `\n\n₹${order.total_amount.toFixed(2)} will be refunded to your Dairy Wallet immediately.`
        : '';
    if (!confirm(`Cancel order ${order.order_number}?${refundHint}`)) return;

    this.busy.set(true);
    this.api.cancelOrder(order.id).subscribe({
      next: () => {
        this.busy.set(false);
        this.toast(
          order.payment_status === 'Paid'
            ? `Order ${order.order_number} cancelled & ₹${order.total_amount.toFixed(0)} refunded to Dairy Wallet!`
            : `Order ${order.order_number} cancelled.`
        );
        this.loadAll();
      },
      error: (err) => {
        this.busy.set(false);
        this.toast(err?.error?.detail || 'Could not cancel order.', true);
      },
    });
  }

  toast(msg: string, isError = false, showCartBtn = false): void {
    if (isError) {
      this.errorMsg.set(msg);
      this.message.set('');
    } else {
      this.message.set(msg);
      this.errorMsg.set('');
    }
    this.floatingToast.set({
      text: msg,
      type: isError ? 'error' : 'success',
      showCartBtn,
    });
    if (this.toastTimer) clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => {
      this.message.set('');
      this.errorMsg.set('');
      this.floatingToast.set(null);
    }, 3800);
  }

  dismissToast(): void {
    this.floatingToast.set(null);
    if (this.toastTimer) clearTimeout(this.toastTimer);
  }

  ngOnDestroy(): void {
    this.stopUpiPolling();
    if (this.toastTimer) clearTimeout(this.toastTimer);
    if (this.notifPollTimer) clearInterval(this.notifPollTimer);
  }

  // Cart Actions
  getCartItemQty(productId: string): number {
    return this.cart().find((c) => c.product.id === productId)?.qty || 0;
  }

  addToCart(product: Product): void {
    if (product.stock_qty <= 0) return;
    const list = [...this.cart()];
    const idx = list.findIndex((c) => c.product.id === product.id);
    if (idx >= 0) {
      if (list[idx].qty < product.stock_qty) {
        list[idx] = { ...list[idx], qty: list[idx].qty + 1 };
      } else {
        this.toast(`Max available stock (${product.stock_qty}) already in cart.`, true);
        return;
      }
    } else {
      list.push({ product, qty: 1 });
    }
    this.cart.set(list);
    this.toast(`Added ${product.name} (${product.unit_size}) to cart!`, false, true);
  }

  updateCartQty(productId: string, delta: number): void {
    const next = this.cart()
      .map((entry) => {
        if (entry.product.id !== productId) return entry;
        const newQty = entry.qty + delta;
        if (newQty > entry.product.stock_qty) return entry;
        return { ...entry, qty: newQty };
      })
      .filter((entry) => entry.qty > 0);
    this.cart.set(next);
  }

  getCartDiscount(): number {
    return this.orderType === 'subscription' ? this.cartSubtotal() * 0.1 : 0;
  }

  placeOrder(): void {
    if (this.cart().length === 0) return;
    if (this.checkoutPayment === 'UPI / Online') {
      const total = Math.max(0, Number((this.cartSubtotal() - this.getCartDiscount()).toFixed(2)));
      this.openUpiModal({
        mode: 'cart_checkout',
        title: 'Scan & Pay via UPI',
        subtitle: `${this.cartCount()} item(s) · ${this.checkoutSlot} delivery slot`,
        amount: total,
        note: `PureMeadow Order (${this.orderType === 'subscription' ? 'Sub' : 'One-Time'})`,
        orders: [],
      });
      return;
    }
    this.submitOrderRequest();
  }

  private submitOrderRequest(paymentRef?: string): void {
    this.busy.set(true);
    const payload = {
      items: this.cart().map((c) => ({ product_id: c.product.id, qty: c.qty })),
      order_type: this.orderType,
      delivery_slot: this.checkoutSlot,
      delivery_address: this.checkoutAddress,
      payment_method: this.checkoutPayment,
      payment_reference: paymentRef || undefined,
      notes: this.checkoutNotes,
    };
    this.api.createOrder(payload).subscribe({
      next: (order) => {
        this.busy.set(false);
        this.cart.set([]);
        this.cartOpen.set(false);
        this.upiModal.set(null);
        this.checkoutNotes = '';
        this.upiRefInput = '';
        this.toast(
          paymentRef
            ? `Payment received & Order ${order.order_number} confirmed!`
            : `Order ${order.order_number} placed for ${order.delivery_slot} delivery!`
        );
        this.activeTab.set('orders');
        this.loadAll();
      },
      error: (err) => {
        this.busy.set(false);
        this.toast(err?.error?.detail || 'Failed to place order.', true);
      },
    });
  }

  // Subscription Actions
  openSubscribeModal(p: Product): void {
    this.subModalProduct.set(p);
    this.subQty = 1;
    this.subFreq = 'Daily';
    this.subSlot = this.profileForm.delivery_slot;
  }

  confirmSubscription(): void {
    const prod = this.subModalProduct();
    if (!prod) return;
    this.busy.set(true);
    this.api
      .createSubscription({
        product_id: prod.id,
        qty: this.subQty,
        frequency: this.subFreq,
        delivery_slot: this.subSlot,
      })
      .subscribe({
        next: () => {
          this.busy.set(false);
          this.subModalProduct.set(null);
          this.toast(`Started ${this.subFreq} subscription for ${prod.name}!`);
          this.activeTab.set('subscriptions');
          this.loadAll();
        },
        error: (err) => {
          this.busy.set(false);
          this.toast(err?.error?.detail || 'Could not start subscription.', true);
        },
      });
  }

  toggleSub(sub: Subscription): void {
    const nextStatus = sub.status === 'active' ? 'paused' : 'active';
    this.api.toggleSubscription(sub.id, nextStatus).subscribe({
      next: () => {
        this.toast(`${sub.product_name} subscription ${nextStatus}.`);
        this.loadAll();
      },
      error: (err) => this.toast(err?.error?.detail || 'Failed to update subscription.', true),
    });
  }

  changeSubSlot(sub: Subscription, slot: 'Morning' | 'Evening'): void {
    this.api.updateSubscription(sub.id, { delivery_slot: slot }).subscribe({
      next: () => {
        this.toast(`Updated ${sub.product_name} slot to ${slot}.`);
        this.loadAll();
      },
    });
  }

  cancelSub(sub: Subscription): void {
    if (!confirm(`Cancel your ${sub.frequency} subscription for ${sub.product_name}?`)) return;
    this.api.deleteSubscription(sub.id).subscribe({
      next: () => {
        this.toast('Subscription cancelled.');
        this.loadAll();
      },
    });
  }

  // Wallet Top-Up
  openWalletModal(): void {
    this.walletTopupAmount = 500;
    this.walletModalOpen.set(true);
  }

  proceedWalletTopup(): void {
    const amt = Number(this.walletTopupAmount);
    if (!amt || amt < 10 || amt > 50000) {
      this.toast('Enter an amount between ₹10 and ₹50,000.', true);
      return;
    }
    this.walletModalOpen.set(false);
    this.openUpiModal({
      mode: 'wallet_topup',
      title: 'Add Money to Dairy Wallet',
      subtitle: 'Instant checkout credit after UPI verification',
      amount: Number(amt.toFixed(2)),
      note: `Wallet Top-Up ₹${amt.toFixed(0)}`,
      orders: [],
    });
  }

  // Billing, UPI QR & Profile
  payOrder(order: Order): void {
    this.openUpiModal({
      mode: 'single_order',
      title: `Pay Invoice · ${order.order_number}`,
      subtitle: `${order.delivery_slot} slot · ${order.items.length} item(s)`,
      amount: Number(order.total_amount),
      note: `Bill ${order.order_number}`,
      orders: [order],
    });
  }

  payAllDues(): void {
    const unpaid: Order[] = this.billing().unpaid_orders || [];
    if (!unpaid.length) return;
    const total = unpaid.reduce((sum, o) => sum + Number(o.total_amount || 0), 0);
    this.openUpiModal({
      mode: 'all_dues',
      title: 'Pay All Pending Dues',
      subtitle: `${unpaid.length} unpaid invoice(s) combined`,
      amount: Number(total.toFixed(2)),
      note: `PureMeadow Dues (${unpaid.length} bills)`,
      orders: unpaid,
    });
  }

  private async openUpiModal(state: UpiModalState): Promise<void> {
    this.stopUpiPolling();
    this.upiRefInput = '';
    this.upiCopied.set(false);
    this.upiQrDataUrl.set('');
    this.upiSessionId.set('');
    this.upiPaymentStatus.set('pending');
    this.upiVerifiedUtr.set('');
    this.upiVerifiedBy.set('');
    this.upiModal.set(state);

    // 1. Create a tracked payment session on the backend for webhook + polling auto-verification
    this.api
      .initiateUpiPayment({
        mode: state.mode,
        amount: state.amount,
        note: state.note,
        order_ids: state.orders.map((o) => o.id),
      })
      .subscribe({
        next: async (session) => {
          this.upiSessionId.set(session.session_id);
          this.upiDeepLink.set(session.upi_uri);
          this.upiSimulationEnabled.set(!!session.simulation_enabled);
          if (session.upi_id) {
            this.upiConfig.set({
              upi_id: session.upi_id,
              merchant_name: session.merchant_name || 'PureMeadow Dairy Farm',
            });
          }
          try {
            const dataUrl = await QRCode.toDataURL(session.upi_uri, {
              width: 240,
              margin: 2,
              color: { dark: '#0f172a', light: '#ffffff' },
            });
            this.upiQrDataUrl.set(dataUrl);
          } catch {
            this.toast('Could not generate UPI QR code.', true);
          }
          this.startUpiPolling(session.session_id, state);
        },
        error: async () => {
          // Graceful fallback QR generation if backend session fails
          const cfg = this.upiConfig();
          const params = new URLSearchParams({
            pa: cfg.upi_id,
            pn: cfg.merchant_name,
            am: state.amount.toFixed(2),
            cu: 'INR',
            tn: state.note,
          });
          const fallbackUri = `upi://pay?${params.toString()}`;
          this.upiDeepLink.set(fallbackUri);
          const dataUrl = await QRCode.toDataURL(fallbackUri, {
            width: 240,
            margin: 2,
            color: { dark: '#0f172a', light: '#ffffff' },
          });
          this.upiQrDataUrl.set(dataUrl);
        },
      });
  }

  private startUpiPolling(sessionId: string, state: UpiModalState): void {
    this.stopUpiPolling();
    this.upiPollTimer = setInterval(() => {
      this.api.getPaymentStatus(sessionId).subscribe({
        next: (res) => {
          if (res.status === 'paid') {
            this.stopUpiPolling();
            this.upiPaymentStatus.set('paid');
            this.upiVerifiedUtr.set(res.utr);
            this.upiVerifiedBy.set(res.verified_by || 'Payment Gateway Webhook');
            if (state.mode === 'cart_checkout') {
              // Automatically place the paid order in MongoDB
              this.submitOrderRequest(res.utr);
            } else if (state.mode === 'wallet_topup') {
              this.toast(`₹${state.amount.toFixed(0)} added to Dairy Wallet! (UTR: ${res.utr})`);
              this.loadAll();
            } else {
              this.toast(`Payment auto-verified! (UTR: ${res.utr})`);
              this.loadAll();
            }
          } else if (res.status === 'expired' || res.status === 'failed') {
            this.stopUpiPolling();
            this.upiPaymentStatus.set(res.status);
          }
        },
      });
    }, 2200);
  }

  private stopUpiPolling(): void {
    if (this.upiPollTimer) {
      clearInterval(this.upiPollTimer);
      this.upiPollTimer = null;
    }
  }

  simulateBankScanPayment(): void {
    const sid = this.upiSessionId();
    if (!sid) return;
    this.busy.set(true);
    this.api.simulatePaymentWebhook(sid).subscribe({
      next: () => {
        this.busy.set(false);
        this.toast('Bank webhook fired — verifying automatically...');
        // Next poll (within ~2s) automatically transitions the modal to Verified!
      },
      error: (err) => {
        this.busy.set(false);
        this.toast(err?.error?.detail || 'Simulation failed.', true);
      },
    });
  }

  copyUpiId(): void {
    const id = this.upiConfig().upi_id;
    navigator.clipboard?.writeText(id).then(() => {
      this.upiCopied.set(true);
      setTimeout(() => this.upiCopied.set(false), 2000);
    });
  }

  confirmUpiPayment(method: 'UPI / Online' | 'Wallet' = 'UPI / Online'): void {
    const state = this.upiModal();
    if (!state) return;
    this.stopUpiPolling();

    const ref =
      method === 'Wallet'
        ? 'WALLET-SETTLED'
        : this.upiRefInput.trim() || `UPI-${Date.now().toString().slice(-8)}`;

    if (state.mode === 'cart_checkout') {
      this.submitOrderRequest(ref);
      return;
    }

    if (state.mode === 'wallet_topup') {
      this.busy.set(true);
      this.api.topupWallet({ amount: state.amount, payment_reference: ref }).subscribe({
        next: (res) => {
          this.busy.set(false);
          this.upiModal.set(null);
          this.upiRefInput = '';
          this.toast(`₹${res.added_amount.toFixed(0)} added to Dairy Wallet! Balance: ₹${res.wallet_balance.toFixed(0)}`);
          this.loadAll();
        },
        error: (err) => {
          this.busy.set(false);
          this.toast(err?.error?.detail || 'Wallet top-up failed.', true);
        },
      });
      return;
    }

    this.busy.set(true);
    Promise.all(
      state.orders.map((o) =>
        this.api
          .markOrderPaid(o.id, { payment_method: method, payment_reference: ref })
          .toPromise()
      )
    )
      .then(() => {
        this.busy.set(false);
        this.upiModal.set(null);
        this.upiRefInput = '';
        this.toast(
          state.mode === 'all_dues'
            ? `All ${state.orders.length} pending bills paid via ${method}!`
            : `Invoice ${state.orders[0].order_number} settled via ${method} (Ref: ${ref})!`
        );
        this.loadAll();
      })
      .catch((err) => {
        this.busy.set(false);
        this.toast(err?.error?.detail || 'Payment confirmation failed.', true);
      });
  }

  closeUpiModal(): void {
    this.stopUpiPolling();
    this.upiModal.set(null);
    this.upiQrDataUrl.set('');
    this.upiRefInput = '';
    this.upiPaymentStatus.set('pending');
  }

  saveProfile(): void {
    this.auth.updateProfile(this.profileForm).subscribe({
      next: () => {
        this.checkoutAddress = this.profileForm.address;
        this.checkoutSlot = this.profileForm.delivery_slot;
        this.toast('Delivery schedule & address updated!');
      },
      error: (err) => this.toast(err?.error?.detail || 'Could not update profile.', true),
    });
  }

  getStockClass(status: string): string {
    if (status === 'In Stock') return 'badge badge-in-stock';
    if (status === 'Limited Stock') return 'badge badge-limited';
    return 'badge badge-out';
  }

  getStepIndex(status: string): number {
    return this.trackingSteps.indexOf(status);
  }

  getInitials(name: string): string {
    return name
      .split(' ')
      .map((n) => n[0])
      .join('')
      .slice(0, 2)
      .toUpperCase();
  }

  printInvoice(): void {
    window.print();
  }
}

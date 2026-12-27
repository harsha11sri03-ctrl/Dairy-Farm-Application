import { Component, OnInit, computed, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { Product, SubscriptionPlan } from '../../core/models';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { LanguageSwitcherComponent } from '../../shared/language-switcher.component';

@Component({
  selector: 'app-landing',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslatePipe, LanguageSwitcherComponent],
  templateUrl: './landing.component.html',
  styleUrls: ['./landing.component.scss'],
})
export class LandingComponent implements OnInit {
  products = signal<Product[]>([]);
  categories = signal<string[]>([]);
  plans = signal<SubscriptionPlan[]>([]);
  farmInfo = signal<any>({
    brand_name: 'PureMeadow Dairy Farm',
    delivery_timings: { morning: '5:30 AM – 7:30 AM', evening: '5:00 PM – 7:30 PM' },
    service_areas: ['Indiranagar', 'Koramangala', 'Whitefield', 'Jayanagar', 'HSR Layout', 'Green Valley'],
    stats: { happy_families: 450, products_count: 10, freshness_hours: 4, lab_purity_score: 99.8 },
  });

  selectedCategory = signal<string>('All');
  searchQuery = signal<string>('');
  loading = signal<boolean>(true);
  mobileMenuOpen = signal<boolean>(false);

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

  constructor(
    private api: ApiService,
    public auth: AuthService,
    private router: Router
  ) {}

  ngOnInit(): void {
    this.api.getPublicCatalog().subscribe({
      next: (res) => {
        this.products.set(res.products);
        this.categories.set(['All', ...res.categories]);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });

    this.api.getPublicPlans().subscribe({
      next: (res) => this.plans.set(res.plans),
    });

    this.api.getFarmInfo().subscribe({
      next: (res) => this.farmInfo.set(res),
    });
  }

  getStockBadgeClass(status: string): string {
    if (status === 'In Stock') return 'badge badge-in-stock';
    if (status === 'Limited Stock') return 'badge badge-limited';
    return 'badge badge-out';
  }

  orderOrLogin(): void {
    const user = this.auth.currentUser();
    if (user) {
      this.router.navigate([this.auth.getRoleHome(user.role)]);
    } else {
      this.router.navigate(['/signup']);
    }
  }

  goDashboard(): void {
    const user = this.auth.currentUser();
    if (user) {
      this.router.navigate([this.auth.getRoleHome(user.role)]);
    }
  }

  scrollTo(id: string): void {
    this.mobileMenuOpen.set(false);
    const el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
}

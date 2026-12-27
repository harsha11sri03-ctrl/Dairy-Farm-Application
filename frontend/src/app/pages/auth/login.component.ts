import { Component, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { LanguageSwitcherComponent } from '../../shared/language-switcher.component';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslatePipe, LanguageSwitcherComponent],
  styleUrls: ['./auth.scss'],
  template: `
    <div class="auth-page">
      <aside class="auth-visual">
        <a routerLink="/" class="dash-brand" style="border:none;padding:0;margin:0;">
          <div class="brand-mark">PM</div>
          <div class="brand-text">
            <strong>PureMeadow</strong>
            <span>Dairy Farm Management</span>
          </div>
        </a>

        <div class="visual-copy">
          <h2>One unified portal for Customers, Storekeepers &amp; Admins.</h2>
          <p>Sign in with your account email and we'll automatically direct you to your role workspace.</p>
        </div>

        <div class="visual-points">
          <span>🔒 JWT Role Auth</span>
          <span>🥛 Live Inventory</span>
          <span>🚚 Slot Fulfillment</span>
        </div>
      </aside>

      <main class="auth-panel">
        <div class="auth-card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;gap:10px;">
            <a routerLink="/" class="auth-back" style="margin-bottom:0;">{{ 'auth.back' | t }}</a>
            <app-language-switcher></app-language-switcher>
          </div>
          <h1>{{ 'auth.loginTitle' | t }}</h1>
          <p class="auth-sub">{{ 'auth.loginSub' | t }}</p>

          @if (error()) {
            <div class="alert alert-danger">{{ error() }}</div>
          }

          <form (ngSubmit)="submit()" #f="ngForm">
            <div class="field">
              <label for="email">{{ 'auth.email' | t }}</label>
              <input
                id="email"
                name="email"
                type="email"
                [(ngModel)]="email"
                required
                placeholder="you@example.com"
              />
            </div>

            <div class="field">
              <label for="password">{{ 'auth.password' | t }}</label>
              <input
                id="password"
                name="password"
                type="password"
                [(ngModel)]="password"
                required
                placeholder="••••••••"
              />
            </div>

            <button class="btn btn-primary btn-lg w-full" type="submit" [disabled]="loading()">
              {{ loading() ? ('auth.signingIn' | t) : ('auth.signIn' | t) }}
            </button>
          </form>

          <div class="demo-box">
            <div class="demo-title">{{ 'auth.demoTitle' | t }}</div>
            <div class="demo-grid">
              <button type="button" class="demo-btn" (click)="fillDemo('customer')">
                <strong>Customer</strong>
                <span>Order &amp; Track</span>
              </button>
              <button type="button" class="demo-btn" (click)="fillDemo('storekeeper')">
                <strong>Storekeeper</strong>
                <span>Stock &amp; Logs</span>
              </button>
              <button type="button" class="demo-btn" (click)="fillDemo('admin')">
                <strong>Admin</strong>
                <span>KPIs &amp; CRUD</span>
              </button>
            </div>
          </div>

          <div class="auth-switch">
            {{ 'auth.newCustomer' | t }} <a routerLink="/signup">{{ 'auth.createLink' | t }}</a>
          </div>
        </div>
      </main>
    </div>
  `,
})
export class LoginComponent {
  email = '';
  password = '';
  loading = signal(false);
  error = signal('');

  constructor(private auth: AuthService, private router: Router) {
    const existing = this.auth.currentUser();
    if (this.auth.isLoggedIn() && existing) {
      this.router.navigate([this.auth.getRoleHome(existing.role)]);
    }
  }

  fillDemo(role: 'admin' | 'storekeeper' | 'customer'): void {
    this.error.set('');
    if (role === 'admin') {
      this.email = 'admin@puremeadow.com';
      this.password = 'Admin@123';
    } else if (role === 'storekeeper') {
      this.email = 'storekeeper@puremeadow.com';
      this.password = 'Store@123';
    } else {
      this.email = 'customer@puremeadow.com';
      this.password = 'Customer@123';
    }
  }

  submit(): void {
    if (!this.email || !this.password) {
      this.error.set('Please enter both email and password.');
      return;
    }
    this.loading.set(true);
    this.error.set('');
    this.auth.login(this.email, this.password).subscribe({
      next: (res) => {
        this.loading.set(false);
        this.router.navigate([this.auth.getRoleHome(res.user.role)]);
      },
      error: (err) => {
        this.loading.set(false);
        this.error.set(err?.error?.detail || 'Login failed. Please check your credentials.');
      },
    });
  }
}

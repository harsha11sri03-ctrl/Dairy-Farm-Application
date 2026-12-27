import { Component, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { LanguageSwitcherComponent } from '../../shared/language-switcher.component';

@Component({
  selector: 'app-signup',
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
          <h2>Start getting fresh morning milk in 30 seconds.</h2>
          <p>Sign up as a Customer to order fresh dairy, pick your delivery slot, and manage daily subscriptions.</p>
        </div>

        <div class="visual-points">
          <span>🌅 5:30 AM Delivery</span>
          <span>⏸️ Pause Anytime</span>
          <span>💰 Up to 15% Off Plans</span>
        </div>
      </aside>

      <main class="auth-panel">
        <div class="auth-card" style="max-width:500px;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;gap:10px;">
            <a routerLink="/" class="auth-back" style="margin-bottom:0;">{{ 'auth.back' | t }}</a>
            <app-language-switcher></app-language-switcher>
          </div>
          <h1>{{ 'auth.signupTitle' | t }}</h1>
          <p class="auth-sub">{{ 'auth.signupSub' | t }}</p>

          @if (error()) {
            <div class="alert alert-danger">{{ error() }}</div>
          }

          <form (ngSubmit)="submit()">
            <div class="form-grid">
              <div class="field">
                <label>{{ 'auth.fullName' | t }}</label>
                <input name="name" [(ngModel)]="form.name" required placeholder="Priya Sharma" />
              </div>
              <div class="field">
                <label>{{ 'auth.phone' | t }}</label>
                <input name="phone" [(ngModel)]="form.phone" required placeholder="+91 98765 43210" />
              </div>
            </div>

            <div class="field">
              <label>{{ 'auth.email' | t }}</label>
              <input name="email" type="email" [(ngModel)]="form.email" required placeholder="you@example.com" />
            </div>

            <div class="form-grid">
              <div class="field">
                <label>{{ 'auth.password' | t }}</label>
                <input name="password" type="password" [(ngModel)]="form.password" required minlength="6" placeholder="Min 6 characters" />
              </div>
              <div class="field">
                <label>{{ 'auth.slot' | t }}</label>
                <select name="delivery_slot" [(ngModel)]="form.delivery_slot">
                  <option value="Morning">{{ 'status.Morning' | t }} (5:30 – 7:30 AM)</option>
                  <option value="Evening">{{ 'status.Evening' | t }} (5:00 – 7:30 PM)</option>
                </select>
              </div>
            </div>

            <div class="field">
              <label>{{ 'auth.address' | t }}</label>
              <textarea name="address" rows="2" [(ngModel)]="form.address" required placeholder="House / Flat, Street, Neighborhood"></textarea>
            </div>

            <button class="btn btn-fresh btn-lg w-full" type="submit" [disabled]="loading()">
              {{ loading() ? '...' : ('auth.createSubmit' | t) }}
            </button>
          </form>

          <div class="auth-switch">
            {{ 'auth.alreadyHave' | t }} <a routerLink="/login">{{ 'auth.signIn' | t }}</a>
          </div>
        </div>
      </main>
    </div>
  `,
})
export class SignupComponent {
  form = {
    name: '',
    email: '',
    phone: '',
    password: '',
    address: '',
    delivery_slot: 'Morning' as 'Morning' | 'Evening',
  };
  loading = signal(false);
  error = signal('');

  constructor(private auth: AuthService, private router: Router) {}

  submit(): void {
    if (!this.form.name || !this.form.email || !this.form.password || !this.form.address || !this.form.phone) {
      this.error.set('Please complete all required fields.');
      return;
    }
    this.loading.set(true);
    this.error.set('');
    this.auth.register(this.form).subscribe({
      next: () => {
        this.loading.set(false);
        this.router.navigate(['/customer']);
      },
      error: (err) => {
        this.loading.set(false);
        this.error.set(err?.error?.detail || 'Could not register account. Please verify your details.');
      },
    });
  }
}

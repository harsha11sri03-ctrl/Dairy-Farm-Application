import { Routes } from '@angular/router';
import { roleGuard } from './core/auth.guard';
import { LandingComponent } from './pages/landing/landing.component';
import { LoginComponent } from './pages/auth/login.component';
import { SignupComponent } from './pages/auth/signup.component';

export const routes: Routes = [
  { path: '', component: LandingComponent },
  { path: 'login', component: LoginComponent },
  { path: 'signup', component: SignupComponent },
  {
    path: 'customer',
    loadComponent: () =>
      import('./pages/customer/customer-dashboard.component').then((m) => m.CustomerDashboardComponent),
    canActivate: [roleGuard(['customer'])],
  },
  {
    path: 'storekeeper',
    loadComponent: () =>
      import('./pages/storekeeper/storekeeper-dashboard.component').then((m) => m.StorekeeperDashboardComponent),
    canActivate: [roleGuard(['storekeeper'])],
  },
  {
    path: 'admin',
    loadComponent: () =>
      import('./pages/admin/admin-dashboard.component').then((m) => m.AdminDashboardComponent),
    canActivate: [roleGuard(['admin'])],
  },
  { path: '**', redirectTo: '' },
];

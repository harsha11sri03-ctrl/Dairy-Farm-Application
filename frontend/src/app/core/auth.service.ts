import { Injectable, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, tap } from 'rxjs';
import { User } from './models';

export const API_BASE = 'https://dairy-farm-application-zbsr.onrender.com/api';

interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly tokenKey = 'puremeadow_token';
  private readonly userKey = 'puremeadow_user';

  currentUser = signal<User | null>(this.loadStoredUser());

  constructor(private http: HttpClient, private router: Router) {}

  private loadStoredUser(): User | null {
    try {
      const raw = localStorage.getItem(this.userKey);
      return raw ? (JSON.parse(raw) as User) : null;
    } catch {
      return null;
    }
  }

  getToken(): string | null {
    return localStorage.getItem(this.tokenKey);
  }

  isLoggedIn(): boolean {
    return !!this.getToken() && !!this.currentUser();
  }

  getRoleHome(role: string): string {
    if (role === 'admin') return '/admin';
    if (role === 'storekeeper') return '/storekeeper';
    return '/customer';
  }

  login(email: string, password: string): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${API_BASE}/auth/login`, { email, password }).pipe(
      tap((res) => this.persistSession(res))
    );
  }

  register(payload: {
    name: string;
    email: string;
    phone: string;
    password: string;
    address: string;
    delivery_slot: 'Morning' | 'Evening';
  }): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${API_BASE}/auth/register`, payload).pipe(
      tap((res) => this.persistSession(res))
    );
  }

  refreshMe(): Observable<User> {
    return this.http.get<User>(`${API_BASE}/auth/me`).pipe(
      tap((user) => {
        localStorage.setItem(this.userKey, JSON.stringify(user));
        this.currentUser.set(user);
      })
    );
  }

  updateProfile(payload: {
    name?: string;
    phone?: string;
    address?: string;
    delivery_slot?: 'Morning' | 'Evening';
  }): Observable<User> {
    return this.http.put<User>(`${API_BASE}/auth/profile`, payload).pipe(
      tap((user) => {
        localStorage.setItem(this.userKey, JSON.stringify(user));
        this.currentUser.set(user);
      })
    );
  }

  private persistSession(res: AuthResponse): void {
    localStorage.setItem(this.tokenKey, res.access_token);
    localStorage.setItem(this.userKey, JSON.stringify(res.user));
    this.currentUser.set(res.user);
  }

  logout(): void {
    localStorage.removeItem(this.tokenKey);
    localStorage.removeItem(this.userKey);
    this.currentUser.set(null);
    this.router.navigate(['/login']);
  }
}

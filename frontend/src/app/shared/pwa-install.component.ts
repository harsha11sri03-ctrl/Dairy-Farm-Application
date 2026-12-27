import { Component, OnDestroy, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';

interface BeforeInstallPromptEvent extends Event {
  prompt(): Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

@Component({
  selector: 'app-pwa-install',
  standalone: true,
  imports: [CommonModule],
  template: `
    @if (showBanner()) {
      <div class="pwa-install-banner" role="dialog" aria-label="Install Healthy Morning App">
        <img src="icons/icon-72x72.png" alt="Healthy Morning icon" class="pwa-icon" />
        <div class="pwa-copy">
          <strong>Install Healthy Morning</strong>
          @if (isIosSafari()) {
            <small>Tap <b>Share</b> then <b>"Add to Home Screen"</b> to install.</small>
          } @else {
            <small>Get quick access from your home screen — works offline!</small>
          }
        </div>
        <div class="pwa-actions">
          @if (!isIosSafari()) {
            <button type="button" class="btn btn-primary btn-sm" (click)="install()">
              Install
            </button>
          }
          <button type="button" class="pwa-dismiss" (click)="dismiss()" aria-label="Dismiss">✕</button>
        </div>
      </div>
    }
  `,
  styles: [`
    .pwa-install-banner {
      position: fixed;
      left: 16px;
      bottom: 16px;
      z-index: 1600;
      display: flex;
      align-items: center;
      gap: 12px;
      background: rgba(255, 255, 255, 0.98);
      backdrop-filter: blur(10px);
      border: 1px solid var(--sky-200);
      border-radius: 16px;
      padding: 10px 14px;
      box-shadow: 0 18px 40px rgba(15, 23, 42, 0.16);
      max-width: min(92vw, 390px);
      @media (max-width: 960px) {
        left: 12px;
        right: 12px;
        bottom: calc(78px + env(safe-area-inset-bottom));
        max-width: none;
      }
    }

    .pwa-icon {
      width: 42px;
      height: 42px;
      border-radius: 11px;
      flex-shrink: 0;
    }

    .pwa-copy {
      flex: 1;
      min-width: 0;

      strong {
        display: block;
        font-size: 0.88rem;
        color: var(--ink-900);
      }
      small {
        display: block;
        font-size: 0.75rem;
        color: var(--ink-500);
        line-height: 1.3;
      }
    }

    .pwa-actions {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .pwa-dismiss {
      border: none;
      background: transparent;
      color: var(--ink-400);
      font-size: 0.95rem;
      cursor: pointer;
      padding: 4px;

      &:hover { color: var(--ink-900); }
    }
  `],
})
export class PwaInstallComponent implements OnInit, OnDestroy {
  private readonly dismissKey = 'healthy_morning_pwa_dismissed';
  private deferredPrompt: BeforeInstallPromptEvent | null = null;

  showBanner = signal(false);
  isIosSafari = signal(false);

  private readonly onBeforeInstall = (ev: Event) => {
    ev.preventDefault();
    this.deferredPrompt = ev as BeforeInstallPromptEvent;
    if (!sessionStorage.getItem(this.dismissKey) && !this.isStandalone()) {
      this.showBanner.set(true);
    }
  };

  private readonly onAppInstalled = () => {
    this.showBanner.set(false);
    this.deferredPrompt = null;
  };

  ngOnInit(): void {
    if (typeof window === 'undefined' || this.isStandalone()) return;

    window.addEventListener('beforeinstallprompt', this.onBeforeInstall);
    window.addEventListener('appinstalled', this.onAppInstalled);

    // Show subtle "Add to Home Screen" tip for iOS Safari (no beforeinstallprompt event there)
    const ua = navigator.userAgent || '';
    const isIos = /iPad|iPhone|iPod/.test(ua);
    const isSafari = /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS/.test(ua);
    if (isIos && isSafari && !sessionStorage.getItem(this.dismissKey)) {
      this.isIosSafari.set(true);
      this.showBanner.set(true);
    }
  }

  ngOnDestroy(): void {
    if (typeof window === 'undefined') return;
    window.removeEventListener('beforeinstallprompt', this.onBeforeInstall);
    window.removeEventListener('appinstalled', this.onAppInstalled);
  }

  private isStandalone(): boolean {
    return (
      window.matchMedia('(display-mode: standalone)').matches ||
      (navigator as any).standalone === true
    );
  }

  async install(): Promise<void> {
    if (!this.deferredPrompt) return;
    await this.deferredPrompt.prompt();
    const { outcome } = await this.deferredPrompt.userChoice;
    this.deferredPrompt = null;
    if (outcome === 'accepted') {
      this.showBanner.set(false);
    } else {
      this.dismiss();
    }
  }

  dismiss(): void {
    this.showBanner.set(false);
    try {
      sessionStorage.setItem(this.dismissKey, '1');
    } catch {
      // ignore
    }
  }
}

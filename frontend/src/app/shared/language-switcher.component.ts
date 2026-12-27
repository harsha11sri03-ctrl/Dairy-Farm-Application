import { Component, ElementRef, HostListener, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { I18nService } from '../core/i18n/i18n.service';
import { LangCode } from '../core/i18n/translations';

@Component({
  selector: 'app-language-switcher',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="lang-wrap">
      <button
        type="button"
        class="lang-trigger"
        (click)="open.set(!open())"
        [attr.aria-expanded]="open()"
        aria-label="Select preferred language"
      >
        <span class="globe">🌐</span>
        <span class="label">{{ i18n.currentLanguageOption.nativeLabel }}</span>
        <span class="caret">▾</span>
      </button>

      @if (open()) {
        <div class="lang-menu" role="menu">
          <div class="lang-menu-head">{{ i18n.t('lang.menuTitle') }}</div>

          @for (lang of i18n.languages; track lang.code) {
            <button
              type="button"
              class="lang-item"
              [class.active]="i18n.currentLang() === lang.code"
              (click)="select(lang.code)"
              role="menuitem"
            >
              <div>
                <strong>{{ lang.nativeLabel }}</strong>
                <small>{{ lang.label }} · {{ lang.regionHint }}</small>
              </div>
              @if (i18n.currentLang() === lang.code) {
                <span class="check">✓</span>
              }
            </button>
          }

          <button
            type="button"
            class="lang-detect"
            [disabled]="i18n.detectingLocation()"
            (click)="detect()"
          >
            📍 {{ i18n.detectingLocation() ? i18n.t('lang.detecting') : i18n.t('lang.detectBtn') }}
          </button>
        </div>
      }
    </div>
  `,
  styles: [`
    .lang-wrap {
      position: relative;
      display: inline-block;
    }

    .lang-trigger {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 11px;
      border-radius: 999px;
      border: 1px solid var(--border-slate);
      background: var(--bg-white);
      color: var(--ink-900);
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
      white-space: nowrap;

      &:hover {
        border-color: var(--sky-500);
        background: var(--sky-50);
      }

      .caret { font-size: 0.7rem; color: var(--ink-500); }
    }

    .lang-menu {
      position: absolute;
      right: 0;
      top: calc(100% + 8px);
      width: 245px;
      background: #fff;
      border: 1px solid var(--border-soft);
      border-radius: 16px;
      box-shadow: var(--shadow-lg);
      padding: 8px;
      z-index: 1500;
    }

    .lang-menu-head {
      font-size: 0.72rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--ink-500);
      padding: 6px 10px 8px;
      border-bottom: 1px solid #f1ede4;
      margin-bottom: 4px;
    }

    .lang-item {
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border: none;
      background: transparent;
      text-align: left;
      padding: 8px 10px;
      border-radius: 10px;
      cursor: pointer;
      transition: background 0.12s ease;

      strong {
        display: block;
        font-size: 0.88rem;
        color: var(--ink-900);
      }
      small {
        display: block;
        font-size: 0.71rem;
        color: var(--ink-500);
      }
      .check {
        color: var(--green-600);
        font-weight: 800;
      }

      &:hover {
        background: var(--bg-cream);
      }
      &.active {
        background: var(--sky-50);
      }
    }

    .lang-detect {
      width: 100%;
      margin-top: 6px;
      padding: 8px 10px;
      border: 1px dashed var(--sky-200);
      background: var(--sky-50);
      color: var(--sky-700);
      border-radius: 10px;
      font-size: 0.79rem;
      font-weight: 700;
      cursor: pointer;
      transition: all 0.15s ease;

      &:hover:not(:disabled) {
        background: var(--sky-100);
      }
      &:disabled {
        opacity: 0.6;
        cursor: wait;
      }
    }
  `],
})
export class LanguageSwitcherComponent {
  open = signal(false);

  constructor(public i18n: I18nService, private elRef: ElementRef) {}

  select(code: LangCode): void {
    this.i18n.setLang(code);
    this.open.set(false);
  }

  detect(): void {
    this.i18n.detectByLocation();
    this.open.set(false);
  }

  @HostListener('document:click', ['$event'])
  onDocClick(ev: MouseEvent): void {
    if (this.open() && !this.elRef.nativeElement.contains(ev.target)) {
      this.open.set(false);
    }
  }
}

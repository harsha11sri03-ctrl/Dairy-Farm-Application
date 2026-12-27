import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { I18nService } from '../core/i18n/i18n.service';

@Component({
  selector: 'app-language-banner',
  standalone: true,
  imports: [CommonModule],
  template: `
    @if (i18n.suggestedLanguageOption; as sug) {
      <div class="lang-suggest-bar" role="status">
        <div class="lsb-text">
          <span>🌐</span>
          <span>
            {{ i18n.t('lang.bannerPrefix') }}
            <strong>{{ i18n.suggestedRegion() }}</strong> —
            {{ i18n.t('lang.bannerAsk') }}
            <strong>{{ sug.nativeLabel }} ({{ sug.label }})</strong>?
          </span>
        </div>
        <div class="lsb-actions">
          <button type="button" class="btn btn-fresh btn-sm" (click)="i18n.acceptSuggestion()">
            {{ sug.nativeLabel }} ✓
          </button>
          <button type="button" class="btn btn-outline btn-sm" (click)="i18n.dismissSuggestion()">
            {{ i18n.t('lang.bannerKeep') }}
          </button>
        </div>
      </div>
    }
  `,
  styles: [`
    .lang-suggest-bar {
      position: fixed;
      top: calc(10px + env(safe-area-inset-top));
      left: 50%;
      transform: translateX(-50%);
      z-index: 2000;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
      background: rgba(255, 255, 255, 0.98);
      backdrop-filter: blur(10px);
      border: 1px solid var(--sky-200);
      border-radius: 16px;
      padding: 10px 14px;
      box-shadow: 0 18px 40px rgba(15, 23, 42, 0.16);
      width: min(94vw, 680px);
    }

    .lsb-text {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 0.87rem;
      color: var(--ink-700);

      strong {
        color: var(--ink-900);
      }
    }

    .lsb-actions {
      display: flex;
      align-items: center;
      gap: 8px;
    }
  `],
})
export class LanguageBannerComponent {
  constructor(public i18n: I18nService) {}
}

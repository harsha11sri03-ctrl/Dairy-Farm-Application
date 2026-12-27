import { Injectable, signal } from '@angular/core';
import {
  LangCode,
  LanguageOption,
  STATE_TO_LANG,
  SUPPORTED_LANGUAGES,
  TRANSLATIONS,
} from './translations';
import { EXTRA_TRANSLATIONS } from './extra-translations';

@Injectable({ providedIn: 'root' })
export class I18nService {
  private readonly storageKey = 'healthy_morning_lang';
  private readonly dismissKey = 'healthy_morning_lang_dismissed';

  readonly languages: LanguageOption[] = SUPPORTED_LANGUAGES;

  currentLang = signal<LangCode>(this.loadSavedLang());
  suggestedLang = signal<LangCode | null>(null);
  suggestedRegion = signal<string>('');
  detectingLocation = signal<boolean>(false);

  constructor() {
    // Only auto-suggest if user hasn't explicitly chosen a language or dismissed the prompt
    if (!localStorage.getItem(this.storageKey) && !sessionStorage.getItem(this.dismissKey)) {
      this.autoSuggestFromBrowserOrIp();
    }
    this.syncHtmlLang(this.currentLang());
  }

  private loadSavedLang(): LangCode {
    try {
      const saved = localStorage.getItem(this.storageKey) as LangCode | null;
      if (saved && saved in TRANSLATIONS) return saved;
    } catch {
      // ignore storage restrictions
    }
    return 'en';
  }

  private syncHtmlLang(code: LangCode): void {
    if (typeof document !== 'undefined') {
      document.documentElement.lang = code;
    }
  }

  get currentLanguageOption(): LanguageOption {
    return (
      this.languages.find((l) => l.code === this.currentLang()) || this.languages[0]
    );
  }

  get suggestedLanguageOption(): LanguageOption | null {
    const code = this.suggestedLang();
    if (!code) return null;
    return this.languages.find((l) => l.code === code) || null;
  }

  t(key: string, fallback?: string): string {
    const lang = this.currentLang();
    return (
      EXTRA_TRANSLATIONS[lang]?.[key] ||
      TRANSLATIONS[lang]?.[key] ||
      EXTRA_TRANSLATIONS.en[key] ||
      TRANSLATIONS.en[key] ||
      fallback ||
      key
    );
  }

  setLang(code: LangCode): void {
    this.currentLang.set(code);
    this.suggestedLang.set(null);
    this.syncHtmlLang(code);
    try {
      localStorage.setItem(this.storageKey, code);
    } catch {
      // ignore
    }
  }

  acceptSuggestion(): void {
    const code = this.suggestedLang();
    if (code) this.setLang(code);
  }

  dismissSuggestion(): void {
    this.suggestedLang.set(null);
    try {
      sessionStorage.setItem(this.dismissKey, '1');
    } catch {
      // ignore
    }
  }

  private mapStateToLang(regionText: string): LangCode | null {
    const lower = (regionText || '').trim().toLowerCase();
    for (const [state, lang] of Object.entries(STATE_TO_LANG)) {
      if (lower.includes(state)) return lang;
    }
    return null;
  }

  private autoSuggestFromBrowserOrIp(): void {
    // 1. Zero-prompt browser language check first
    if (typeof navigator !== 'undefined' && navigator.languages?.length) {
      for (const l of navigator.languages) {
        const prefix = l.split('-')[0].toLowerCase() as LangCode;
        if (prefix !== 'en' && prefix in TRANSLATIONS) {
          this.suggestedLang.set(prefix);
          this.suggestedRegion.set('your browser language');
          return;
        }
      }
    }

    // 2. Non-blocking approximate IP region lookup (gracefully fails offline)
    if (typeof fetch === 'undefined') return;
    fetch('https://ipapi.co/json/', { method: 'GET' })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!data) return;
        const region = data.region || data.city || '';
        const matched = this.mapStateToLang(region);
        if (matched && matched !== this.currentLang()) {
          this.suggestedLang.set(matched);
          this.suggestedRegion.set(region);
        }
      })
      .catch(() => {
        // Offline or blocked — silent fallback to Preferred Language menu
      });
  }

  /** Triggered explicitly by the user from the "Detect from my location" menu button. */
  detectByLocation(): void {
    if (typeof navigator === 'undefined') return;
    this.detectingLocation.set(true);

    const finishIpFallback = () => {
      fetch('https://ipapi.co/json/')
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          this.detectingLocation.set(false);
          const region = data?.region || '';
          const lang = this.mapStateToLang(region);
          if (lang) {
            this.suggestedLang.set(lang);
            this.suggestedRegion.set(region);
          }
        })
        .catch(() => this.detectingLocation.set(false));
    };

    if (!navigator.geolocation) {
      finishIpFallback();
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const { latitude, longitude } = pos.coords;
        fetch(
          `https://nominatim.openstreetmap.org/reverse?format=json&lat=${latitude}&lon=${longitude}`
        )
          .then((r) => (r.ok ? r.json() : null))
          .then((data) => {
            this.detectingLocation.set(false);
            const state = data?.address?.state || data?.address?.city || '';
            const lang = this.mapStateToLang(state);
            if (lang) {
              this.suggestedLang.set(lang);
              this.suggestedRegion.set(state);
            } else {
              this.suggestedLang.set('en');
              this.suggestedRegion.set(state || 'your area');
            }
          })
          .catch(() => finishIpFallback());
      },
      () => finishIpFallback(),
      { timeout: 6000 }
    );
  }
}

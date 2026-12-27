import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { LanguageBannerComponent } from './shared/language-banner.component';
import { PwaInstallComponent } from './shared/pwa-install.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, LanguageBannerComponent, PwaInstallComponent],
  template: `
    <app-language-banner></app-language-banner>
    <router-outlet></router-outlet>
    <app-pwa-install></app-pwa-install>
  `,
})
export class App {}

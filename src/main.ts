import { inject, provideAppInitializer } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';
import { RouteReuseStrategy, provideRouter, withComponentInputBinding, withPreloading, PreloadAllModules } from '@angular/router';
import { IonicRouteStrategy, provideIonicAngular } from '@ionic/angular/standalone';
//new line
import { provideHttpClient } from '@angular/common/http';
//end new line
import { routes } from './app/app.routes';
import { AppComponent } from './app/app.component';
import { I18nService } from './app/i18n/i18n.service';
import { InstallService, keepOffline } from './app/install.service';

bootstrapApplication(AppComponent, {
  providers: [
    { provide: RouteReuseStrategy, useClass: IonicRouteStrategy },
    provideIonicAngular(),
    provideRouter(routes, withPreloading(PreloadAllModules), withComponentInputBinding()),
    // The page appears in the language of the reader from the start
    provideAppInitializer(() => inject(I18nService).load()),
    // It must listen before the browser makes its offer
    provideAppInitializer(() => void inject(InstallService)),
    //new line
     provideHttpClient(),
  ],
}).then(() => setTimeout(keepOffline, 6000));  // after the page has loaded everything it needs

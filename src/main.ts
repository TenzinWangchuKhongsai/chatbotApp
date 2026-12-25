import { inject, provideAppInitializer } from '@angular/core';
import { bootstrapApplication } from '@angular/platform-browser';
import { RouteReuseStrategy, provideRouter, withPreloading, PreloadAllModules } from '@angular/router';
import { IonicRouteStrategy, provideIonicAngular } from '@ionic/angular/standalone';
//new line
import { provideHttpClient } from '@angular/common/http';
//end new line
import { routes } from './app/app.routes';
import { AppComponent } from './app/app.component';
import { I18nService } from './app/i18n/i18n.service';

bootstrapApplication(AppComponent, {
  providers: [
    { provide: RouteReuseStrategy, useClass: IonicRouteStrategy },
    provideIonicAngular(),
    provideRouter(routes, withPreloading(PreloadAllModules)),
    // The page appears in the language of the reader from the start
    provideAppInitializer(() => inject(I18nService).load()),
    //new line
     provideHttpClient(),
  ],
});

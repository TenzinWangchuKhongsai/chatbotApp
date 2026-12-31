import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: 'home', loadComponent: () => import('./home/home.page').then(m => m.HomePage) },
  { path: 'topic/:id', loadComponent: () => import('./topics/topic.page').then(m => m.TopicPage) },
  { path: 'about', loadComponent: () => import('./about/about.page').then(m => m.AboutPage) },
  { path: 'app-info', loadComponent: () => import('./app-info/app-info.page').then(m => m.AppInfoPage) },
  { path: 'privacy', loadComponent: () => import('./privacy/privacy.page').then(m => m.PrivacyPage) }, 
  { path: 'login', loadComponent: () => import('./login/login.page').then(m => m.LoginPage) },
  { path: '', redirectTo: 'home', pathMatch: 'full' },
  { path: '**', redirectTo: 'home' },
];

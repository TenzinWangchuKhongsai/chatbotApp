import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { IonContent } from '@ionic/angular/standalone';

@Component({
  selector: 'app-info',
  templateUrl: './app-info.page.html',
  styleUrls: ['./app-info.page.scss'],
  standalone: true,
  imports: [CommonModule, IonContent],
})
export class AppInfoPage {
  constructor(private router: Router) {}
  goBack() { this.router.navigate(['/home']); }
}
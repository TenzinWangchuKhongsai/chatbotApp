import { Component, inject } from '@angular/core';
import { IonApp, IonRouterOutlet } from '@ionic/angular/standalone';
import { addIcons } from 'ionicons';
import {
  addOutline, arrowUpOutline, bookOutline, bookmark, bookmarkOutline, callOutline, chatbubbleOutline, checkmarkOutline,
  chevronDownOutline, closeOutline, copyOutline, createOutline, downloadOutline, flagOutline, gitCompareOutline, imageOutline, informationCircleOutline, languageOutline,
  lockClosedOutline, menuOutline, micOutline, moonOutline, scaleOutline, shareSocialOutline, stopOutline, textOutline,
  sunnyOutline, timeOutline, trashOutline, volumeHighOutline,
} from 'ionicons/icons';
import { ThemeService } from './theme.service';

@Component({
  selector: 'app-root',
  templateUrl: 'app.component.html',
  imports: [IonApp, IonRouterOutlet],
})
export class AppComponent {
  constructor() {
    inject(ThemeService);  // The chosen look is there on every page from the start
    addIcons({
      addOutline, arrowUpOutline, bookOutline, bookmark, bookmarkOutline, callOutline, chatbubbleOutline, checkmarkOutline,
      chevronDownOutline, closeOutline, copyOutline, createOutline, downloadOutline, flagOutline, gitCompareOutline, imageOutline, informationCircleOutline, languageOutline,
      lockClosedOutline, menuOutline, micOutline, moonOutline, scaleOutline, shareSocialOutline, stopOutline, textOutline,
      sunnyOutline, timeOutline, trashOutline, volumeHighOutline,
    });
  }
}

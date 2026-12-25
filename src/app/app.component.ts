import { Component } from '@angular/core';
import { IonApp, IonRouterOutlet } from '@ionic/angular/standalone';
import { addIcons } from 'ionicons';
import {
  addOutline, arrowUpOutline, bookmark, bookmarkOutline, callOutline, chatbubbleOutline, checkmarkOutline,
  chevronDownOutline, closeOutline, copyOutline, imageOutline, informationCircleOutline, languageOutline,
  lockClosedOutline, menuOutline, micOutline, moonOutline, scaleOutline, shareSocialOutline, stopOutline,
  sunnyOutline, timeOutline, trashOutline, volumeHighOutline,
} from 'ionicons/icons';

@Component({
  selector: 'app-root',
  templateUrl: 'app.component.html',
  imports: [IonApp, IonRouterOutlet],
})
export class AppComponent {
  constructor() {
    addIcons({
      addOutline, arrowUpOutline, bookmark, bookmarkOutline, callOutline, chatbubbleOutline, checkmarkOutline,
      chevronDownOutline, closeOutline, copyOutline, imageOutline, informationCircleOutline, languageOutline,
      lockClosedOutline, menuOutline, micOutline, moonOutline, scaleOutline, shareSocialOutline, stopOutline,
      sunnyOutline, timeOutline, trashOutline, volumeHighOutline,
    });
  }
}

import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { IonContent } from '@ionic/angular/standalone';

import { environment } from '../../environments/environment';

@Component({
  selector: 'app-login',
  templateUrl: './login.page.html',
  styleUrls: ['./login.page.scss'],
  standalone: true,
  imports: [CommonModule, FormsModule, IonContent]
})
export class LoginPage {
  // Authentication states
  // 1: Enter Email
  // 2: Enter OTP
  // 3: Password (Register or Login)
  step: 1 | 2 | 3 = 1;

  email = '';
  otpCode = '';
  password = '';
  confirmPassword = '';
  private verificationToken = '';  // Proves the email was verified; needed to register

  // After OTP verification, we no longer know if user is new (anti-enumeration).
  // We try register first; if that fails, fall back to login.
  isRegisterMode = true;
  isLoading = false;
  errorMessage = '';
  successMessage = '';

  constructor(private router: Router) {}

  goBack() {
    if (this.step > 1) {
      this.step = (this.step - 1) as 1 | 2 | 3;
      this.errorMessage = '';
      this.successMessage = '';
    } else {
      this.router.navigate(['/home']);
    }
  }

  /** Sends a form to the backend. Problems are returned as an error message for the user. */
  private async post(path: string, body: object): Promise<{ status: number; data?: any; error?: string }> {
    this.isLoading = true;
    this.errorMessage = '';
    this.successMessage = '';

    try {
      const res = await fetch(`${environment.apiUrl}/auth/${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',  // SECURITY: Send/receive HttpOnly cookies
        body: JSON.stringify(body)
      });
      const data = await res.json().catch(() => null);
      if (res.ok) return { status: res.status, data };
      return {
        status: res.status,
        error: typeof data?.detail === 'string' ? data.detail : 'Something went wrong. Please check what you entered.'
      };
    } catch {
      return { status: 0, error: 'Could not reach the server. Please check your internet connection and try again.' };
    } finally {
      this.isLoading = false;
    }
  }

  // ── Step 1: Send OTP ──────────────────────────────────────────────────────

  async handleEmailSubmit() {
    if (!this.email || !this.email.includes('@')) {
      this.errorMessage = 'Please enter a valid email address.';
      return;
    }

    const { error } = await this.post('send-otp', { email: this.email });
    if (error) {
      this.errorMessage = error;
      return;
    }

    // SECURITY: Server no longer returns is_new_user (anti-enumeration)
    this.successMessage = 'If this email is valid, a verification code has been sent.';
    this.step = 2;
  }

  // ── Step 2: Verify OTP ────────────────────────────────────────────────────

  async handleOtpVerify() {
    if (!this.otpCode || this.otpCode.length < 6) {
      this.errorMessage = 'Please enter a 6-digit verification code.';
      return;
    }

    const { error, data } = await this.post('verify-otp', { email: this.email, code: this.otpCode });
    if (error) {
      this.errorMessage = error;
      return;
    }

    this.verificationToken = data.verification_token;
    this.successMessage = 'Verification successful!';
    this.isRegisterMode = true; // Start with register attempt
    this.step = 3;
  }

  // ── Step 3: Password (Register or Login) ──────────────────────────────────

  async handlePasswordSubmit() {
    if (!this.password || this.password.length < 12) {
      this.errorMessage = 'Password must be at least 12 characters.';
      return;
    }

    if (this.isRegisterMode && this.password !== this.confirmPassword) {
      this.errorMessage = 'Passwords do not match.';
      return;
    }

    const user = { email: this.email, password: this.password };
    const { status, error } = this.isRegisterMode
      ? await this.post('register', { ...user, verification_token: this.verificationToken })
      : await this.post('login', user);

    if (this.isRegisterMode && status === 400) {
      // The user may already exist, so try login instead
      this.isRegisterMode = false;
      this.confirmPassword = '';
      this.errorMessage = 'This account may already exist. Please enter your password to sign in.';
      return;
    }
    if (this.isRegisterMode && status === 401) {
      // More than 10 minutes have passed since the code was entered
      this.step = 1;
      this.otpCode = '';
    }
    if (error) {
      this.errorMessage = error;
      return;
    }

    // SECURITY: JWT is now in an HttpOnly cookie — no localStorage needed
    this.successMessage = this.isRegisterMode
      ? 'Account created successfully!'
      : 'Signed in successfully!';

    setTimeout(() => {
      this.router.navigate(['/home']);
    }, 1500);
  }

  // ── Toggle between Register and Login ─────────────────────────────────────

  toggleAuthMode() {
    this.isRegisterMode = !this.isRegisterMode;
    this.errorMessage = '';
    this.confirmPassword = '';
  }
}

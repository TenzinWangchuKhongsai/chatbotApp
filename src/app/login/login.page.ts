import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { IonContent } from '@ionic/angular/standalone';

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

  // After OTP verification, we no longer know if user is new (anti-enumeration).
  // We try register first; if that fails, fall back to login.
  isRegisterMode = true;
  isLoading = false;
  errorMessage = '';
  successMessage = '';

  // Use relative path so the Angular dev-server proxy forwards to the backend.
  // For native (Capacitor) builds, set this to the actual server URL via environment.ts.
  private readonly API_URL = '/auth';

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

  // ── Step 1: Send OTP ──────────────────────────────────────────────────────

  async handleEmailSubmit() {
    if (!this.email || !this.email.includes('@')) {
      this.errorMessage = 'Please enter a valid email address.';
      return;
    }

    this.isLoading = true;
    this.errorMessage = '';
    this.successMessage = '';

    try {
      let response: Response;
      try {
        response = await fetch(`${this.API_URL}/send-otp`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',
          body: JSON.stringify({ email: this.email })
        });
      } catch (networkErr) {
        this.errorMessage =
          'Could not connect to the server. Please make sure the backend is running on http://localhost:5000 and try again.';
        this.isLoading = false;
        return;
      }

      if (response.status === 429) {
        this.errorMessage = 'Too many requests. Please try again later.';
        this.isLoading = false;
        return;
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Something went wrong. Please try again.');
      }

      // SECURITY: Server no longer returns is_new_user (anti-enumeration)
      this.successMessage = 'If this email is valid, a verification code has been sent.';
      this.step = 2;
    } catch (err: any) {
      this.errorMessage = err.message || 'An error occurred. Please try again.';
    } finally {
      this.isLoading = false;
    }
  }

  // ── Step 2: Verify OTP ────────────────────────────────────────────────────

  async handleOtpVerify() {
    if (!this.otpCode || this.otpCode.length < 6) {
      this.errorMessage = 'Please enter a 6-digit verification code.';
      return;
    }

    this.isLoading = true;
    this.errorMessage = '';
    this.successMessage = '';

    try {
      let response: Response;
      try {
        response = await fetch(`${this.API_URL}/verify-otp`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',
          body: JSON.stringify({ email: this.email, code: this.otpCode })
        });
      } catch (networkErr) {
        this.errorMessage =
          'Could not connect to the server. Please make sure the backend is running on http://localhost:5000 and try again.';
        this.isLoading = false;
        return;
      }

      if (response.status === 429) {
        this.errorMessage = 'Too many attempts. Please request a new code.';
        this.isLoading = false;
        return;
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Invalid verification credentials.');
      }

      this.successMessage = 'Verification successful!';
      this.isRegisterMode = true; // Start with register attempt
      this.step = 3;
    } catch (err: any) {
      this.errorMessage = err.message || 'An error occurred. Please try again.';
    } finally {
      this.isLoading = false;
    }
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

    this.isLoading = true;
    this.errorMessage = '';
    this.successMessage = '';

    const endpoint = this.isRegisterMode ? 'register' : 'login';
    const payload = { email: this.email, password: this.password };

    try {
      let response: Response;
      try {
        response = await fetch(`${this.API_URL}/${endpoint}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',  // SECURITY: Send/receive HttpOnly cookies
          body: JSON.stringify(payload)
        });
      } catch (networkErr) {
        this.errorMessage =
          'Could not connect to the server. Please make sure the backend is running on http://localhost:5000 and try again.';
        this.isLoading = false;
        return;
      }

      if (response.status === 429) {
        this.errorMessage = 'Too many attempts. Please try again later.';
        this.isLoading = false;
        return;
      }

      const data = await response.json();

      if (!response.ok) {
        // If register failed (user may already exist), try login instead
        if (this.isRegisterMode) {
          this.isRegisterMode = false;
          this.confirmPassword = '';
          this.isLoading = false;
          this.errorMessage = 'This account may already exist. Please enter your password to sign in.';
          return;
        }
        throw new Error(data.detail || 'Invalid email or password.');
      }

      // SECURITY: JWT is now in an HttpOnly cookie — no localStorage needed
      this.successMessage = this.isRegisterMode
        ? 'Account created successfully!'
        : 'Signed in successfully!';

      setTimeout(() => {
        this.router.navigate(['/home']);
      }, 1500);
    } catch (err: any) {
      this.errorMessage = err.message || 'An error occurred. Please try again.';
    } finally {
      this.isLoading = false;
    }
  }

  // ── Toggle between Register and Login ─────────────────────────────────────

  toggleAuthMode() {
    this.isRegisterMode = !this.isRegisterMode;
    this.errorMessage = '';
    this.confirmPassword = '';
  }
}

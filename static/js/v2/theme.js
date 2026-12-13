/**
 * Theme Manager - Light/Dark Mode Switching
 * 
 * Features:
 * - Prevents FOUC (Flash of Unstyled Content)
 * - Standard Hell; Systemeinstellung wird bewusst nicht uebernommen
 * - Persists user choice in localStorage
 * - Smooth transitions
 * - Accessibility compliant
 */

class ThemeManager {
  constructor() {
    this.themeKey = 'theme';
    this.defaultTheme = 'light';
    this.html = document.documentElement;

    this.init();
  }

  /**
   * Initialize theme on page load
   * Must run BEFORE CSS loads to prevent FOUC
   */
  init() {
    // Get theme from localStorage or system preference
    const theme = this.getTheme();
    
    // Apply immediately (before CSS loads)
    this.applyTheme(theme, false); // false = no transition on init

    // Kein Listener auf die Systemeinstellung: Standard ist immer Hell, bis
    // man selbst umschaltet (Entscheid 05/2026). Ein Systemwechsel hatte
    // vorher das Theme geaendert, der Schalter zeigte aber weiter Hell (A-098).
  }

  /**
   * Get current theme
   * Priority: localStorage > Standard (Hell), solange keine gespeicherte Wahl
   */
  getTheme() {
    const saved = localStorage.getItem(this.themeKey);
    if (saved && (saved === 'light' || saved === 'dark')) {
      return saved;
    }
    return this.defaultTheme;
  }

  /**
   * Apply theme to document
   * @param {string} theme - 'light' or 'dark'
   * @param {boolean} transition - Enable smooth transition
   */
  applyTheme(theme, transition = true) {
    // Validate theme
    if (theme !== 'light' && theme !== 'dark') {
      console.warn(`Invalid theme: ${theme}. Using default.`);
      theme = this.defaultTheme;
    }

    // Set data attribute (triggers CSS custom properties)
    this.html.setAttribute('data-theme', theme);
    
    // Update meta theme-color for mobile browsers
    this.updateMetaThemeColor(theme);
    
    // Dispatch custom event for other scripts
    this.html.dispatchEvent(new CustomEvent('themechange', {
      detail: { theme }
    }));

    // Enable transitions after initial load
    if (transition) {
      this.enableTransitions();
    }
  }

  /**
   * Toggle between light and dark
   */
  toggle() {
    const current = this.getCurrentTheme();
    const newTheme = current === 'dark' ? 'light' : 'dark';
    this.setTheme(newTheme);
    return newTheme;
  }

  /**
   * Set theme explicitly (saves to localStorage)
   * @param {string} theme - 'light' or 'dark'
   */
  setTheme(theme) {
    // Save preference (overrides system preference)
    localStorage.setItem(this.themeKey, theme);
    
    // Apply theme
    this.applyTheme(theme, true);
  }

  /**
   * Gespeicherte Wahl entfernen und Standard (Hell) anwenden.
   * Name aus Kompatibilitaetsgruenden beibehalten; es gibt keinen Systemmodus.
   */
  resetToSystem() {
    localStorage.removeItem(this.themeKey);
    this.applyTheme(this.defaultTheme, true);
  }

  /**
   * Update meta theme-color for mobile browsers
   */
  updateMetaThemeColor(theme) {
    let metaThemeColor = document.querySelector('meta[name="theme-color"]');
    if (!metaThemeColor) {
      metaThemeColor = document.createElement('meta');
      metaThemeColor.setAttribute('name', 'theme-color');
      document.head.appendChild(metaThemeColor);
    }
    
    // Use your brand colors
    const colors = {
      dark: '#1b232e',  // Logo Navy Dark
      light: '#ffffff'   // White
    };
    
    metaThemeColor.setAttribute('content', colors[theme] || colors[this.defaultTheme]);
  }

  /**
   * Enable smooth transitions (only after initial load)
   */
  enableTransitions() {
    // Add class to enable transitions
    this.html.classList.add('theme-transition');
    
    // Remove after transition completes
    setTimeout(() => {
      this.html.classList.remove('theme-transition');
    }, 300);
  }

  /**
   * Tatsaechlich angewendetes Theme (aus dem DOM), nicht nur die gespeicherte
   * Wahl. Schalter, Beschriftung und toggle() lesen alle diesen Wert (A-098).
   */
  getCurrentTheme() {
    const applied = this.html.getAttribute('data-theme');
    if (applied === 'light' || applied === 'dark') {
      return applied;
    }
    return this.getTheme();
  }
}

// Create global instance
const themeManager = new ThemeManager();

// Make available globally
window.themeManager = themeManager;

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
  module.exports = themeManager;
}


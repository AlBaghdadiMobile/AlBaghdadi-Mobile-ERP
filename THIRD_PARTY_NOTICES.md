# Third-party source review and notices

The uploaded repositories were reviewed as design/feature references. No application source files were copied wholesale into this project.

- **Notah**: used as a reference for the Arabic RTL installment-oriented page structure and the compact dashboard approach. No Notah source code or Supabase integration was carried over.
- **Dukaan POS**: MIT-licensed repository reviewed for offline POS concepts, per-device IMEI stock, and receivables/installment modelling. Its license text is included here for attribution because its documented concepts influenced the independent design; no repository source file was copied.
- **FixTrack**: reviewed for the used-phone purchase flow only. This project intentionally excludes its repair, warranty, messaging, follow-up, and customer-tracking workflows. No FixTrack source code was copied.
- **HisabBook**, **Mobile Shop ERP**, and **MobileShop**: reviewed as references for inventory, shop management, and local deployment patterns. No source files were copied.
- **Bakry ERP supplied by the user**: Cairo WOFF2 font files were copied from its `fonts/` directory at the user's explicit request. The PyWebView/Windows packaging approach was reimplemented for this project; no Bakry business logic or database content was copied.

The icon artwork, frontend implementation, database schema and local backend in this project were created specifically for معرض البغدادي.

## Dukaan POS MIT License

MIT License

Copyright (c) 2026 Abdul Hannan

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

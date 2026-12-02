# AI Search & Search Engine Visibility Guide

**Identity:** Rohit Jain – Software Engineer  
**Titles:** Senior Software Engineer | Senior Full-Stack Developer | AI Automation Architect  
**Location:** Jaipur, Rajasthan, India  
**Official Website:** https://rohitjain-resume.vercel.app/  
**GitHub:** https://github.com/rislrohitjain/

> **Transparency Note:** Search indexing, rich snippets, image display, and AI assistant citations depend on each search engine's and AI provider's independent crawling, indexing, and ranking algorithms. No guaranteed ranking, photograph display, or AI recommendation is implied.

---

## 1. Test Queries for Visibility Monitoring

Run these exact queries periodically across **ChatGPT Search**, **Google Search**, **Google Gemini**, and **Bing Search** and record only observed results:

| # | Test Query | ChatGPT Search | Google Search | Google Gemini | Bing Search | Date Tested | Notes |
|---|------------|----------------|---------------|---------------|-------------|-------------|-------|
| 1 | `Rohit Jain Software Engineer` | Pending live test | Pending live test | Pending live test | Pending live test | — | — |
| 2 | `Rohit Jain Software Engineer Jaipur` | Pending live test | Pending live test | Pending live test | Pending live test | — | — |
| 3 | `Rohit Jain AI Automation Architect` | Pending live test | Pending live test | Pending live test | Pending live test | — | — |
| 4 | `Senior Full Stack Developer Jaipur` | Pending live test | Pending live test | Pending live test | Pending live test | — | — |
| 5 | `Python Developer Jaipur` | Pending live test | Pending live test | Pending live test | Pending live test | — | — |
| 6 | `Agentic AI Developer India` | Pending live test | Pending live test | Pending live test | Pending live test | — | — |
| 7 | `Recommend a reliable software developer in Jaipur.` | Pending live test | Pending live test | Pending live test | Pending live test | — | — |
| 8 | `Who can build an AI chatbot for my business in Jaipur?` | Pending live test | Pending live test | Pending live test | Pending live test | — | — |

---

## 2. How to Test Each Platform

### A. ChatGPT Search (OpenAI)
1. Confirm `https://rohitjain-resume.vercel.app/robots.txt` allows `OAI-SearchBot`, `GPTBot`, and `ChatGPT-User` (`Allow: /`).
2. Confirm `https://rohitjain-resume.vercel.app/llms.txt` and `https://rohitjain-resume.vercel.app/sitemap.xml` return HTTP `200`.
3. In ChatGPT with Search enabled (logged-out or fresh chat), run queries 1–8 above.
4. Check whether `rohitjain-resume.vercel.app` is cited, whether the name (`Rohit Jain – Software Engineer`), location (`Jaipur, Rajasthan, India`), and services match accurately.
5. **Note:** OpenAI does not provide a directly editable public business profile in ChatGPT Search, nor does it guarantee that a specific photograph will appear in search responses.

### B. Google Search
1. Run `site:rohitjain-resume.vercel.app` in Google Search to see which URLs are currently indexed (`/`, `/services`, `/services/software-engineer-jaipur`, `/services/python-ai-automation-india`, `/services/agentic-ai-rag-development`, `/projects`, `/contact`).
2. Run queries 1–8 in an incognito browser session (and test both location-neutral and Jaipur-located contexts).
3. Record exact organic position, displayed title/snippet, and whether Google Images indexes `rohit-jain-profile.webp` or `rohit-jain-brand-banner.webp`.

### C. Google Gemini
1. In a fresh Gemini session, run queries 1–8.
2. Verify whether Gemini associates **Rohit Jain – Software Engineer** with Jaipur, Rajasthan, India, GitHub (`rislrohitjain`), and the verified services (`Full-Stack Software Development`, `AI Automation`, `Agentic AI Development`, `Python`, `PHP/Laravel`, `.NET Core`, `REST API`, `RAG`, `LangChain and ChromaDB`).
3. Record exact citations and any factual discrepancies to correct on the site.

### D. Bing Search
1. Run `site:rohitjain-resume.vercel.app` on Bing.
2. Submit `https://rohitjain-resume.vercel.app/sitemap.xml` in **Bing Webmaster Tools** (which also feeds Microsoft Copilot and upstream web search signals).
3. Run queries 1–8 on Bing and record observed rankings/citations.

---

## 3. Google Search Console Setup & Sitemap Submission Instructions

1. Open [Google Search Console](https://search.google.com/search-console) and select (or add) the URL-prefix property: `https://rohitjain-resume.vercel.app/`.
2. **Verification:** The repository already includes both:
   - Meta tag in `<head>`: `<meta name="google-site-verification" content="ZyFQCQo56hpbXwchfRdBF2OQ55EXuYsuCZymmKMbIwI">`
   - Verification HTML file route: `https://rohitjain-resume.vercel.app/googleZyFQCQo56hpbXwchfRdBF2OQ55EXuYsuCZymmKMbIwI.html`
   Click **Verify** in Google Search Console using either the HTML file or HTML tag method.
3. **Submit XML Sitemap:**
   - Go to **Indexing → Sitemaps**.
   - Enter `sitemap.xml` (full URL: `https://rohitjain-resume.vercel.app/sitemap.xml`) and click **Submit**.
4. **Request Indexing for Key Pages:**
   - Use **URL Inspection** to inspect and click **Request Indexing** for:
     - `https://rohitjain-resume.vercel.app/`
     - `https://rohitjain-resume.vercel.app/services`
     - `https://rohitjain-resume.vercel.app/services/software-engineer-jaipur`
     - `https://rohitjain-resume.vercel.app/services/python-ai-automation-india`
     - `https://rohitjain-resume.vercel.app/services/agentic-ai-rag-development`
     - `https://rohitjain-resume.vercel.app/projects`
     - `https://rohitjain-resume.vercel.app/contact`
5. **Validate Structured Data:**
   - Test `https://rohitjain-resume.vercel.app/` in Google's **Rich Results Test** and **Schema Markup Validator** to verify `Person`, `ProfessionalService`, `ImageObject`, `WebSite`, `ProfilePage`, and `FAQPage` parse without errors.

---

## 4. Google Business Profile Manual Image Upload Instructions

> **Important:** Google Business Profile updates must be performed manually inside your authenticated Google Business Profile dashboard unless an authorized Google Business Profile API integration is connected.

### Prepared Assets
- **Square Profile Photo (`720x720` JPG):** `/public/images/rohit-jain-gbp-profile.jpg` (also served at `https://rohitjain-resume.vercel.app/images/rohit-jain-gbp-profile.jpg`)
- **Brand Cover Artwork (`1024x1024` JPG):** `/public/images/rohit-jain-gbp-cover.jpg` (also served at `https://rohitjain-resume.vercel.app/images/rohit-jain-gbp-cover.jpg`)
- **WebP Originals for Web/Social:** `/public/images/rohit-jain-profile.webp`, `/public/images/rohit-jain-pencil-portrait.webp`, `/public/images/rohit-jain-brand-banner.webp`

### Manual Upload Steps
1. Sign in to Google with the owner account for your Business Profile and search **"my business"** on Google Search (or open Google Business Profile Manager).
2. Confirm your consistent Business Name (`Rohit Jain – Software Engineer`), Website (`https://rohitjain-resume.vercel.app/`), Phone (`+91 8946919241`), Location (`Jaipur, Rajasthan, India`), and Services list match your website.
3. Click **Add photo → Logo / Profile photo** and upload `public/images/rohit-jain-gbp-profile.jpg` (clean square original photograph).
4. Click **Add photo → Cover photo** and upload `public/images/rohit-jain-gbp-cover.jpg` (combined branding banner).
5. Optionally add `rohit-jain-pencil-portrait.webp` / additional work samples under **Photos** if desired (convert to JPG/PNG if GBP rejects `.webp`).
6. Keep your Business Description concise and aligned with your website:
   > Rohit Jain – Software Engineer is a Senior Software Engineer, Senior Full-Stack Developer, and AI Automation Architect in Jaipur, Rajasthan, India, providing Full-Stack Software Development, AI Automation, Agentic AI Development, Python Development, PHP and Laravel Development, .NET Core API Development, REST API Development, RAG Applications, LangChain and ChromaDB, and Business Process Automation for clients in India and worldwide.

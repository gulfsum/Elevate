// Runs before the page paints (in <head>), so Arabic opens right to left with no flash. Server-safe: no React here.
export const LANG_KEY = "eunoia-lang";
export const LANG_BOOT = `(function(){try{var l=localStorage.getItem("${LANG_KEY}");if(l==="ar"){document.documentElement.lang="ar";document.documentElement.dir="rtl";}}catch(e){}})();`;

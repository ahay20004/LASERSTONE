"use strict";
document.getElementById("private-access-form").addEventListener("submit", event => {
 event.preventDefault();
 const status = document.getElementById("private-access-status");
 let url;
 try { url = new URL(document.getElementById("private-address").value); } catch { status.textContent = "Invalid address / عنوان غير صالح"; return; }
 if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash) { status.textContent = "HTTPS without credentials required / عنوان آمن دون بيانات اعتماد"; return; }
 const link = document.createElement("a");
 link.href = url.href; link.target = "_blank"; link.rel = "noopener noreferrer"; link.referrerPolicy = "no-referrer"; link.click();
 status.textContent = "Access requested; readiness unverified / طُلب الوصول ولم تتحقق الجاهزية";
});

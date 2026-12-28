(() => {
  const ringLength = 2 * Math.PI * 43;
  function updateCountdowns() {
    document.querySelectorAll("[data-countdown]").forEach((wrap) => {
      const deadline = new Date(wrap.dataset.deadline).getTime();
      const remaining = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      const minutes = Math.floor(remaining / 60).toString().padStart(2, "0");
      const seconds = (remaining % 60).toString().padStart(2, "0");
      const label = wrap.querySelector(".ring-time");
      const progress = wrap.querySelector(".ring-progress");
      if (label) label.textContent = `${minutes}:${seconds}`;
      if (progress) {
        progress.style.strokeDasharray = String(ringLength);
        progress.style.strokeDashoffset = String(ringLength * (1 - remaining / 600));
      }
      if (remaining === 0) wrap.classList.add("countdown-finished");
    });
  }
  updateCountdowns();
  window.setInterval(updateCountdowns, 1000);
  document.addEventListener("htmx:afterSwap", updateCountdowns);

  function setupSectionNavigation() {
    const links = [...document.querySelectorAll("[data-section-link]")];
    const sections = links.map((link) => document.getElementById(link.dataset.sectionLink)).filter(Boolean);
    if (!links.length || !sections.length) return;
    const setCurrent = (sectionId) => {
      links.forEach((link) => {
        const active = link.dataset.sectionLink === sectionId;
        link.classList.toggle("is-current", active);
        if (active) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
    };
    const updateCurrent = () => {
      const scrollPosition = window.scrollY + window.innerHeight * 0.35;
      let current = sections[0];
      for (const section of sections) {
        if (section.getBoundingClientRect().top + window.scrollY > scrollPosition) break;
        current = section;
      }
      const atPageEnd = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2;
      if (atPageEnd) current = sections[sections.length - 1];
      setCurrent(current.id);
    };
    links.forEach((link) => link.addEventListener("click", () => setCurrent(link.dataset.sectionLink)));
    window.addEventListener("scroll", updateCurrent, { passive: true });
    window.addEventListener("resize", updateCurrent);
    window.addEventListener("pageshow", updateCurrent);
    requestAnimationFrame(updateCurrent);
  }
  setupSectionNavigation();

  document.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-share-building]");
    if (!button) return;
    const feedback = document.querySelector("[data-invite-feedback]");
    const inviteUrl = new URL(button.dataset.inviteUrl, window.location.origin).href;
    const shareData = {
      title: "Join our building on Borrow in 10",
      text: "Borrow useful things from neighbours in our building.",
      url: inviteUrl,
    };
    button.disabled = true;
    try {
      if (navigator.share) {
        await navigator.share(shareData);
        if (feedback) feedback.textContent = "Invite ready to share.";
      } else if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(inviteUrl);
        if (feedback) feedback.textContent = "Invite link copied.";
      } else {
        if (feedback) feedback.textContent = `Copy this invite link: ${inviteUrl}`;
      }
    } catch (error) {
      if (error?.name !== "AbortError" && feedback) feedback.textContent = "Could not open sharing. Please try again.";
    } finally {
      button.disabled = false;
    }
  });

  const applicationServerKey = (value) => {
    const padding = "=".repeat((4 - value.length % 4) % 4);
    const base64 = (value + padding).replace(/-/g, "+").replace(/_/g, "/");
    return Uint8Array.from(atob(base64), (char) => char.charCodeAt(0));
  };
  const cookie = (name) => document.cookie.split(";").map((part) => part.trim()).find((part) => part.startsWith(`${name}=`))?.slice(name.length + 1) || "";
  let registration;
  if ("serviceWorker" in navigator && document.querySelector("[data-push-button]")) {
    navigator.serviceWorker.register("/service-worker.js").then((value) => {
      registration = value;
      refreshPushButtons();
    }).catch(() => {});
  }
  function refreshPushButtons() {
    document.querySelectorAll("[data-push-button]").forEach((button) => {
      button.hidden = !button.dataset.vapidKey || !("PushManager" in window) || !registration;
      registration?.pushManager.getSubscription().then((subscription) => {
        button.textContent = subscription ? "Turn off alerts" : "Enable alerts";
        button.dataset.subscribed = subscription ? "true" : "false";
      });
    });
  }
  document.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-push-button]");
    if (!button || !registration) return;
    button.disabled = true;
    try {
      const current = await registration.pushManager.getSubscription();
      let response;
      if (current) {
        response = await fetch("/push/unsubscribe/", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-CSRFToken": cookie("csrftoken") }, body: JSON.stringify({ endpoint: current.endpoint }) });
        if (response.ok) await current.unsubscribe();
      } else {
        const permission = await Notification.requestPermission();
        if (permission !== "granted") throw new Error("Allow notifications in your browser to turn on alerts.");
        const subscription = await registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: applicationServerKey(button.dataset.vapidKey) });
        response = await fetch("/push/subscribe/", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-CSRFToken": cookie("csrftoken") }, body: JSON.stringify(subscription.toJSON()) });
        if (!response.ok) await subscription.unsubscribe();
      }
      if (response && !response.ok) throw new Error("Could not update alerts. Please try again.");
      refreshPushButtons();
    } catch (error) {
      button.textContent = error.message || "Alerts unavailable";
    } finally {
      button.disabled = false;
    }
  });
  document.addEventListener("htmx:afterSwap", refreshPushButtons);
})();

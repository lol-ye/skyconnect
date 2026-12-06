(() => {
  const status = document.getElementById("dispatch-refresh-status");
  const flights = document.getElementById("flights-region");
  const outage = document.getElementById("outage-region");
  let refreshing = false;

  function shouldPause() {
    if (document.hidden) return true;

    const focused = document.activeElement;
    const focusedControl = focused?.matches("input, select, button") &&
      (flights.contains(focused) || outage.contains(focused));
    const hasDraft = Array.from(flights.querySelectorAll(".delay-form input:not([type=hidden])"))
      .some((input) => input.value !== "" || input.validity.badInput);
    if (!focusedControl && !hasDraft) return false;

    const paused = "Paused while you edit";
    if (status.textContent !== paused) status.textContent = paused;
    return true;
  }

  function stop() {
    window.clearInterval(timer);
    status.textContent = "Auto-refresh stopped. Reload the page.";
  }

  async function refresh() {
    if (shouldPause() || refreshing) return;
    refreshing = true;

    try {
      const response = await fetch("/dispatch/", {
        method: "GET",
        credentials: "same-origin",
        cache: "no-store",
      });
      if (response.status !== 200 || response.redirected) {
        stop();
        return;
      }

      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      const nextFlights = page.getElementById(flights.id);
      const nextOutage = page.getElementById(outage.id);
      if (!nextFlights || !nextOutage) {
        stop();
        return;
      }

      // The dispatcher may have started editing while the request was in flight.
      if (shouldPause()) return;
      flights.replaceChildren(...nextFlights.childNodes);
      outage.replaceChildren(...nextOutage.childNodes);
      const time = new Date().toISOString().slice(11, 19);
      status.textContent = `Updated ${time} UTC`;
    } catch {
      stop();
    } finally {
      refreshing = false;
    }
  }

  const timer = window.setInterval(refresh, Number(status.dataset.refreshMs));
})();

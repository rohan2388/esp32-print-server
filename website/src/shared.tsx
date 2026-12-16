import { ArrowRight, Plus, Check } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { signup } from "./signup";
export function Brand() {
  return (
    <a className="brand" href="#top">
      <img src="/mark.svg" alt="" width="34" />
      Printlink
    </a>
  );
}
export function Product() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let active = true,
      dispose: (() => void) | undefined;
    import("./model")
      .then(({ mount }) => {
        if (active) dispose = mount(ref.current!);
      })
      .catch(() => {});
    return () => {
      active = false;
      dispose?.();
    };
  }, []);
  return (
    <div
      ref={ref}
      className="product"
      role="img"
      aria-label="Black Printlink adapter with two USB-C ports and a green status light"
    >
      <img src="/product.webp" alt="" />
    </div>
  );
}
const questions = [
  [
    "Will it work with my printer?",
    "Printlink is designed for USB printers that support standard USB printing and have a driver for your computer. We’ve tested the Canon PIXMA G2730 so far. We’ll share more tested models before launch.",
  ],
  [
    "Can I print from my phone?",
    "We’re starting with Windows, Mac and Linux computers. Printlink doesn’t currently support AirPrint or Mopria.",
  ],
  [
    "Can I still scan or copy?",
    "Printlink only handles printing. You can still copy directly on your printer. For scanning, connect it to your computer as usual.",
  ],
  [
    "When can I buy one?",
    "We’re still testing Printlink. Sign up below and we’ll email you when we have a launch date and price.",
  ],
];
function Join() {
  const [state, set] = useState("idle");
  return (
    <section id="notify">
      <div>
        <h2>Coming soon.</h2>
        <p>Get an email when Printlink is ready to order.</p>
      </div>
      {state === "done" ? (
        <p role="status">
          <Check /> You’re on the list. We’ll be in touch!
        </p>
      ) : (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const data = new FormData(e.currentTarget);
            const phone = String(data.get("phone")).trim();
            if (phone && !/^\d{7,15}$/.test(phone.replace(/\D/g, "")))
              return set("phone");
            set("busy");
            try {
              await signup({
                data: { email: String(data.get("email")), phone },
              });
              set("done");
            } catch {
              set("error");
            }
          }}
        >
          <label>
            Email
            <input
              name="email"
              autoComplete="email"
              required
              type="email"
              placeholder="you@example.com"
              pattern=".+@.+[.].+"
              maxLength={254}
            />
          </label>
          <label>
            Phone (optional)
            <input
              name="phone"
              type="tel"
              autoComplete="tel"
              pattern={String.raw`\+?[0-9 \(\).\-]{7,24}`}
              placeholder="Your phone number"
              maxLength={25}
            />
          </label>
          <button disabled={state === "busy"}>
            {state === "busy" ? "Saving…" : "Notify me"} <ArrowRight />
          </button>
          {state === "phone" && (
            <p role="alert">Enter 7 to 15 digits or leave the phone blank.</p>
          )}
          {state === "error" && (
            <p role="alert">Couldn’t save your details. Please try again.</p>
          )}
          <small>
            We’ll only use your details for Printlink launch updates.
          </small>
        </form>
      )}
    </section>
  );
}
export function Details() {
  return (
    <>
      <section id="how">
        <h2>How it works</h2>
        <ol>
          {["Plug it in.", "Connect to Wi-Fi.", "Print as usual."].map(
            (title, i) => (
              <li key={title}>
                <b>0{i + 1}</b>
                <h3>{title}</h3>
                <p>
                  {
                    [
                      "Connect your printer to Printlink with a USB cable and plug in the power.",
                      "Set up Printlink on your home Wi-Fi, then add it as a network printer on your computer.",
                      "Choose your printer in the print menu. Your computer uses its usual driver and sends the job over Wi-Fi.",
                    ][i]
                  }
                </p>
              </li>
            ),
          )}
        </ol>
      </section>
      <section id="faq">
        <h2>FAQ</h2>
        <div>
          {questions.map(([q, a]) => (
            <details key={q}>
              <summary>
                {q}
                <Plus />
              </summary>
              <p>{a}</p>
            </details>
          ))}
        </div>
      </section>
      <Join />
      <footer>
        <Brand />
        <a href="#top">Back to top ↑</a>
      </footer>
    </>
  );
}

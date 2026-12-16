import { createFileRoute, notFound } from "@tanstack/react-router";
import {
  ArrowUpRight,
  ArrowDown,
  Wifi,
  Printer,
  FileText,
  Check,
} from "lucide-react";
import { useState } from "react";
import { Brand, Product, Details } from "../shared";
import "@fontsource/anton/latin-400.css";
import "@fontsource/space-mono/latin-400.css";
import "@fontsource-variable/fraunces";
import "@fontsource-variable/unbounded";
import "@fontsource-variable/archivo";
import "../designs.css";

const variants = {
  orbit: Orbit,
  paper: Paper,
  pulse: Pulse,
  desktop: Desktop,
  studio: Studio,
};
export const Route = createFileRoute("/$design")({
  loader: ({ params }) => {
    if (!Object.hasOwn(variants, params.design)) throw notFound();
  },
  component: Design,
});
function Design() {
  const { design } = Route.useParams();
  const Hero = variants[design as keyof typeof variants];
  return (
    <main id="top" className={"variant " + design} data-design={design}>
      <div className="cover">
        <header>
          <Brand />
          <nav>
            <a href="#how">How it works</a>
            <a href="#faq">FAQ</a>
            <Notify />
          </nav>
        </header>
        <Hero />
      </div>
      <Details />
    </main>
  );
}
function Notify() {
  return (
    <a className="button" href="#notify">
      Notify me <ArrowUpRight />
    </a>
  );
}
function Action() {
  return (
    <div className="actions">
      <Notify />
      <span>Coming soon</span>
    </div>
  );
}
function Orbit() {
  return (
    <div className="orbitScene">
      <div className="orbitCopy">
        <h1>
          Print from
          <br />
          <em>any room.</em>
        </h1>
        <p>
          Give your USB printer Wi-Fi. Print from the sofa, the kitchen or
          wherever you take your laptop.
        </p>
        <Action />
      </div>
      <div className="system">
        {[1, 2, 3, 4].map((n) => (
          <div key={n} aria-hidden="true" className={"ring r" + n}>
            <i>
              {n === 1 ? (
                <Wifi />
              ) : n === 3 ? (
                <Printer />
              ) : n === 4 ? (
                <FileText />
              ) : null}
            </i>
          </div>
        ))}
        <Product />
      </div>
    </div>
  );
}
function Paper() {
  return (
    <div className="spread">
      <div className="stack">
        <div />
        <div />
        <div />
        <div>
          <svg viewBox="0 0 100 120" aria-hidden="true">
            <defs>
              <pattern
                id="dots"
                width="2"
                height="2"
                patternUnits="userSpaceOnUse"
              >
                <circle cx="1" cy="1" r=".47" />
              </pattern>
            </defs>
            <circle cx="50" cy="60" r="44" fill="url(#dots)" />
            <path
              d="M4 8h9M8.5 3.5v9M87 112h9M91.5 107.5v9"
              stroke="black"
              strokeWidth=".5"
            />
          </svg>
        </div>
        <Product />
      </div>
      <div className="paperCopy">
        <h1>
          Old printer.
          <br />
          <em>New tricks.</em>
        </h1>
        <p>
          With Printlink, your USB printer joins your Wi-Fi. Keep the printer
          you love and print from any room.
        </p>
        <Action />
      </div>
    </div>
  );
}
function Pulse() {
  return (
    <div className="pulseScene">
      <h1>
        Cut the cord<span>.</span>
      </h1>
      <p>
        Printlink puts your USB printer on Wi-Fi.
        <br />
        Your laptop can go anywhere at home.
      </p>
      <div className="waves" aria-hidden="true">
        <svg viewBox="0 0 1440 500" preserveAspectRatio="none">
          <defs>
            <linearGradient id="spectrum">
              <stop stopColor="#00faff" />
              <stop offset=".35" stopColor="#5171ff" />
              <stop offset=".65" stopColor="#a45aff" />
              <stop offset="1" stopColor="#ff54c0" />
            </linearGradient>
          </defs>
          {Array.from({ length: 48 }, (_, i) => (
            <path
              key={i}
              fill="none"
              stroke="url(#spectrum)"
              strokeWidth="1.3"
              d={`M-10 ${130 + i * 5} C300 ${-300 + i * 19} 400 ${630 - i * 6} 720 250 S1100 ${-220 + i * 21} 1450 ${340 - i * 5}`}
            />
          ))}
        </svg>
      </div>
      <Product />
      <Action />
    </div>
  );
}
function Desktop() {
  const [printed, setPrinted] = useState(false);
  return (
    <div className="desk">
      <div className="deskCopy">
        <h1>
          Look, Ma.
          <br />
          No wires!
        </h1>
        <p>
          Printlink connects your USB printer to Wi-Fi so you can print without
          plugging in your computer.
        </p>
        <Action />
      </div>
      <div className="window">
        <div className="bar">
          <Printer size={21} /> Print preview <span>▁ □</span>
        </div>
        <div className="preview">
          <div className={"page " + (printed ? "printed" : "")}>
            <Product />
            {printed && (
              <strong>
                <Check /> Printed!
              </strong>
            )}
          </div>
        </div>
        <div className="bar">
          <span>
            <Wifi size={18} /> Printlink
          </span>
          <button onClick={() => setPrinted(!printed)}>
            {printed ? "Reset" : "Try printing"}
          </button>
        </div>
      </div>
    </div>
  );
}
function Studio() {
  return (
    <div className="poster">
      <h1>Printlink</h1>
      <Product />
      <div className="caption">
        <h2>
          Keep your printer.
          <br />
          Give it Wi-Fi.
        </h2>
        <p>
          Connect Printlink to your USB printer and print from a computer on
          your home Wi-Fi.
        </p>
        <a href="#notify">
          Coming soon <ArrowDown />
        </a>
      </div>
    </div>
  );
}

import { createFileRoute } from "@tanstack/react-router";
import { ArrowDown, ArrowUpRight } from "lucide-react";
import { Brand, Product, Details } from "../shared";
export const Route = createFileRoute("/")({ component: Home });
function Home() {
  return (
    <main id="top">
      <div className="hero">
        <header>
          <Brand />
          <nav>
            <a href="#how">How it works</a>
            <a href="#faq">FAQ</a>
            <a className="button" href="#notify">
              Notify me <ArrowUpRight />
            </a>
          </nav>
        </header>
        <div className="stage">
          <div className="intro">
            <h1>
              Your printer,
              <br />
              now wireless.
            </h1>
            <p>
              Printlink connects your USB printer to Wi-Fi so you can print from
              anywhere in your home.
            </p>
            <div className="actions">
              <a className="button" href="#notify">
                Notify me <ArrowUpRight />
              </a>
              <span>Coming soon</span>
            </div>
          </div>
          <Product />
        </div>
        <a className="scroll" href="#how">
          <ArrowDown size={20} />
          Scroll to explore
        </a>
      </div>
      <Details />
    </main>
  );
}

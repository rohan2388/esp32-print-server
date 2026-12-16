import { createFileRoute } from "@tanstack/react-router";
import { ArrowUpRight } from "lucide-react";
import "../gallery.css";
export const Route = createFileRoute("/designs")({
  component: Gallery,
  head: () => ({
    meta: [
      { title: "Printlink — Design gallery" },
      { name: "robots", content: "noindex" },
    ],
  }),
});
function Gallery() {
  return (
    <main className="gallery">
      <h1>Printlink designs</h1>
      <div>
        {["Orbit", "Paper", "Pulse", "Desktop", "Studio", "Original"].map(
          (name, i) => (
            <a href={i === 5 ? "/" : "/" + name.toLowerCase()} key={name}>
              <img
                src={"/designs/" + name.toLowerCase() + ".webp"}
                width="1440"
                height="900"
                alt=""
              />
              <span>
                {name}
                <ArrowUpRight />
              </span>
            </a>
          ),
        )}
      </div>
    </main>
  );
}

import "./tailwind.css";
import "./styles.css";
import "./demo.css";
export const metadata = { title: "BRAHMO Rules Engine", description: "Deterministic knowledge graph filtering" };
export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }

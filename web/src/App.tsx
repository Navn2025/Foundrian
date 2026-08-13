import { Route, Routes } from "react-router-dom";
import Home from "./pages/Home";
import Run from "./pages/Run";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/runs/:runId" element={<Run />} />
    </Routes>
  );
}

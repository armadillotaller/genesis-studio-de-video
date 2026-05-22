import { Routes, Route } from "react-router-dom";
import { Shell } from "./app/Shell";
import Hub from "./screens/Hub";
import Foto from "./screens/Foto";
import I2V from "./screens/I2V";
import T2V from "./screens/T2V";
import Extend from "./screens/Extend";
import Director from "./screens/Director";
import Sculptor from "./screens/Sculptor";
import CameraIA from "./screens/CameraIA";
import Effects from "./screens/Effects";
import Upscale from "./screens/Upscale";
import Personalizador from "./screens/Personalizador";
import Characters from "./screens/Characters";
import Training from "./screens/Training";
import Artists from "./screens/Artists";
import Gallery from "./screens/Gallery";
import Projects from "./screens/Projects";
import Assets from "./screens/Assets";
import Queue from "./screens/Queue";
import Appearance from "./screens/Appearance";
import SettingsScreen from "./screens/Settings";
import SoulPortrait from "./screens/SoulPortrait";
import Oneiric from "./screens/Oneiric";
import Academia from "./screens/Academia";
import FocusStacking from "./screens/FocusStacking";
import ReferentesColecciones from "./screens/ReferentesColecciones";
import ReferentesMovimientos from "./screens/ReferentesMovimientos";
import Books from "./screens/Books";
import Continuity from "./screens/Continuity";
import StoryBible from "./screens/StoryBible";
import ReviewRoom from "./screens/ReviewRoom";
import ExportStudio from "./screens/ExportStudio";
import CraftLibrary from "./screens/CraftLibrary";
import Marketplace from "./screens/Marketplace";

export default function App() {
  return (
    <Shell>
      <Routes>
        <Route path="/" element={<Hub />} />
        <Route path="/soul-portrait" element={<SoulPortrait />} />
        <Route path="/oneiric" element={<Oneiric />} />
        <Route path="/foto" element={<Foto />} />
        <Route path="/i2v" element={<I2V />} />
        <Route path="/t2v" element={<T2V />} />
        <Route path="/extend" element={<Extend />} />
        <Route path="/director" element={<Director />} />
        <Route path="/sculptor" element={<Sculptor />} />
        <Route path="/camera-ia" element={<CameraIA />} />
        <Route path="/effects" element={<Effects />} />
        <Route path="/upscale" element={<Upscale />} />
        <Route path="/personalizador" element={<Personalizador />} />
        <Route path="/characters" element={<Characters />} />
        <Route path="/training" element={<Training />} />
        <Route path="/artists" element={<Artists />} />
        <Route path="/referentes/artistas" element={<Artists />} />
        <Route path="/referentes/colecciones" element={<ReferentesColecciones />} />
        <Route path="/referentes/movimientos" element={<ReferentesMovimientos />} />
        <Route path="/gallery" element={<Gallery />} />
        <Route path="/projects" element={<Projects />} />
        <Route path="/assets" element={<Assets />} />
        <Route path="/queue" element={<Queue />} />
        <Route path="/appearance" element={<Appearance />} />
        <Route path="/settings" element={<SettingsScreen />} />
        <Route path="/academia" element={<Academia />} />
        <Route path="/focus-stacking" element={<FocusStacking />} />
        <Route path="/books" element={<Books />} />
        <Route path="/continuidad" element={<Continuity />} />
        <Route path="/story-bible" element={<StoryBible />} />
        <Route path="/review" element={<ReviewRoom />} />
        <Route path="/export" element={<ExportStudio />} />
        <Route path="/biblioteca-oficio" element={<CraftLibrary />} />
        <Route path="/marketplace" element={<Marketplace />} />
      </Routes>
    </Shell>
  );
}

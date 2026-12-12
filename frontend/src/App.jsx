import { Route, Routes } from 'react-router-dom'
import MainLayout from './components/layout/MainLayout'
import Home from './pages/Home'
import PlantHealth from './pages/PlantHealth'
import AskAgrovanta from './pages/AskAgrovanta'
import CropAdvisory from './pages/CropAdvisory'
import KnowledgeCentre from './pages/KnowledgeCentre'
import About from './pages/About'
import NotFound from './pages/NotFound'

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/plant-health" element={<PlantHealth />} />
        <Route path="/ask" element={<AskAgrovanta />} />
        <Route path="/crop-advisory" element={<CropAdvisory />} />
        <Route path="/knowledge-centre" element={<KnowledgeCentre />} />
        <Route path="/about" element={<About />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}

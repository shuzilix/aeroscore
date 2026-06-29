import { HashRouter, Routes, Route } from 'react-router-dom'
import SiteList from './components/SiteList'
import SiteDetail from './components/SiteDetail'
import Methodology from './components/Methodology'

export default function App() {
  return (
    <HashRouter>
      <Routes>
        <Route path="/" element={<SiteList />} />
        <Route path="/site/:siteName" element={<SiteDetail />} />
        <Route path="/methodology" element={<Methodology />} />
      </Routes>
    </HashRouter>
  )
}

import React from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import Sidebar from './components/layout/Sidebar'
import TopBar from './components/layout/TopBar'
import ProtectedRoute from './components/layout/ProtectedRoute'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import LiveView from './pages/LiveView'
import StudentProfile from './pages/StudentProfile'
import StudentList from './pages/StudentList'
import StudentEnrollment from './pages/StudentEnrollment'
import PostSession from './pages/PostSession'
import OrientationReport from './pages/OrientationReport'
import CameraSettings from './pages/CameraSettings'
import Administration from './pages/Administration'
import Alerts from './pages/Alerts'
import MobileRelay from './pages/MobileRelay'
import { ROLES } from './utils/constants'

function Shell({ children }) {
  return (
    <div className="flex h-screen bg-gray-100">
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-hidden">
        <TopBar />
        <main className="flex-1 overflow-y-auto p-6">
          {children}
        </main>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/mobile/:token" element={<MobileRelay />} />

      <Route path="/" element={
        <ProtectedRoute><Shell><Dashboard /></Shell></ProtectedRoute>
      } />

      <Route path="/live" element={
        <ProtectedRoute allow={[ROLES.ENSEIGNANT, ROLES.ADMIN]}>
          <Shell><LiveView /></Shell>
        </ProtectedRoute>
      } />

      <Route path="/etudiants" element={
        <ProtectedRoute>
          <Shell><StudentList /></Shell>
        </ProtectedRoute>
      } />

      <Route path="/etudiants/:studentId" element={
        <ProtectedRoute>
          <Shell><StudentProfile /></Shell>
        </ProtectedRoute>
      } />

      <Route path="/etudiants/gestion" element={
        <ProtectedRoute allow={[ROLES.ADMIN, ROLES.ENSEIGNANT]}>
          <Shell><StudentEnrollment /></Shell>
        </ProtectedRoute>
      } />

      <Route path="/analyse" element={
        <ProtectedRoute allow={[ROLES.ENSEIGNANT, ROLES.ADMIN]}>
          <Shell><PostSession /></Shell>
        </ProtectedRoute>
      } />

      <Route path="/orientation" element={
        <ProtectedRoute allow={[ROLES.CONSEILLER, ROLES.ADMIN]}>
          <Shell><OrientationReport /></Shell>
        </ProtectedRoute>
      } />

      <Route path="/alertes" element={
        <ProtectedRoute allow={[ROLES.PSYCHOLOGUE, ROLES.ADMIN]}>
          <Shell><Alerts /></Shell>
        </ProtectedRoute>
      } />

      <Route path="/cameras" element={
        <ProtectedRoute allow={[ROLES.ADMIN]}>
          <Shell><CameraSettings /></Shell>
        </ProtectedRoute>
      } />

      <Route path="/admin" element={
        <ProtectedRoute allow={[ROLES.ADMIN]}>
          <Shell><Administration /></Shell>
        </ProtectedRoute>
      } />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

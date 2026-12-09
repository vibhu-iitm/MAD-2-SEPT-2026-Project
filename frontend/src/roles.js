export function homeForRole(user) {
  if (user?.role === 'admin') return '/admin'
  if (user?.role === 'staff') return '/staff'
  if (user?.role === 'trekker') return '/trekker'
  return '/login'
}

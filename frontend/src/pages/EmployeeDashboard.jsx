import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/card';
import { CalendarCheck, LogOut } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';
import { format } from 'date-fns';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const EmployeeDashboard = () => {
  const navigate = useNavigate();
  const [attendance, setAttendance] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAttendance();
  }, []);

  const fetchAttendance = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/employee/attendance`, {
        withCredentials: true,
        headers: {
          Authorization: `Bearer ${localStorage.getItem('token')}`
        }
      });
      setAttendance(response.data);
    } catch (error) {
      toast.error('Failed to fetch attendance');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await axios.post(`${BACKEND_URL}/api/auth/logout`, {}, { withCredentials: true });
      localStorage.removeItem('token');
      toast.success('Logged out successfully');
      navigate('/login');
    } catch (error) {
      toast.error('Logout failed');
    }
  };

  const getAttendanceBadge = (type) => {
    const styles = {
      fulltime: 'bg-green-100 text-green-700 border-green-200',
      parttime: 'bg-blue-100 text-blue-700 border-blue-200',
      present: 'bg-emerald-100 text-emerald-700 border-emerald-200',
      absent: 'bg-red-100 text-red-700 border-red-200'
    };
    return styles[type] || 'bg-gray-100 text-gray-700';
  };

  return (
    <div className="min-h-screen bg-background" data-testid="employee-dashboard">
      {/* Header */}
      <header className="sticky top-0 z-20 w-full bg-background/80 backdrop-blur-md border-b border-border/50">
        <div className="flex items-center justify-between h-16 px-4 md:px-6">
          <div className="flex items-center gap-4">
            <CalendarCheck className="w-6 h-6 text-primary" />
            <h1 className="text-xl font-bold" style={{fontFamily: 'Manrope'}}>My Dashboard</h1>
          </div>
          <Button variant="ghost" size="sm" onClick={handleLogout} data-testid="employee-logout-button">
            <LogOut className="w-4 h-4 mr-2" />
            Logout
          </Button>
        </div>
      </header>

      {/* Content */}
      <main className="p-6 md:p-8 lg:p-10">
        <div className="max-w-6xl mx-auto space-y-8 animate-fadeIn">
          <div className="animate-slideInLeft">
            <h2 className="text-3xl font-bold tracking-tight mb-2" style={{fontFamily: 'Manrope'}}>My Attendance</h2>
            <p className="text-muted-foreground">View your attendance records</p>
          </div>

          {loading ? (
            <div className="text-center py-12">
              <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
              <p className="text-muted-foreground">Loading...</p>
            </div>
          ) : (
            <Card data-testid="attendance-card" className="glass-card animate-slideUp">
              <CardHeader>
                <CardTitle>Attendance Records</CardTitle>
              </CardHeader>
              <CardContent>
                {attendance.length === 0 ? (
                  <div className="text-center py-12 text-muted-foreground">
                    No attendance records found
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead>
                        <tr className="border-b border-border">
                          <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">DATE</th>
                          <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">STATUS</th>
                        </tr>
                      </thead>
                      <tbody>
                        {attendance.map((record, index) => (
                          <tr key={index} className="border-b border-border/50 hover:bg-muted/50 transition-colors">
                            <td className="py-3 px-4">
                              {format(new Date(record.date), 'MMM dd, yyyy')}
                            </td>
                            <td className="py-3 px-4">
                              <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium border ${getAttendanceBadge(record.attendance_type)}`}>
                                {record.attendance_type.toUpperCase()}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      </main>
    </div>
  );
};

export default EmployeeDashboard;
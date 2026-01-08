import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button } from '../ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { ArrowLeft, Calendar, DollarSign } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';
import { format } from 'date-fns';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const UserDetailPage = () => {
  const { userId } = useParams();
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [attendance, setAttendance] = useState([]);
  const [earnings, setEarnings] = useState({ 7: null, 30: null, 365: null });
  const [loading, setLoading] = useState(true);
  const [selectedPeriod, setSelectedPeriod] = useState('7');

  useEffect(() => {
    fetchUserDetails();
  }, [userId]);

  const fetchUserDetails = async () => {
    try {
      const [userRes, attendanceRes] = await Promise.all([
        axios.get(`${BACKEND_URL}/api/admin/users/${userId}`, {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }),
        axios.get(`${BACKEND_URL}/api/admin/attendance?user_id=${userId}`, {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        })
      ]);

      setUser(userRes.data);
      setAttendance(attendanceRes.data);

      // Fetch earnings for different periods
      const earningsData = {};
      for (const days of [7, 30, 365]) {
        const earningsRes = await axios.get(
          `${BACKEND_URL}/api/admin/attendance/earnings/${userId}?days=${days}`,
          {
            withCredentials: true,
            headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
          }
        );
        earningsData[days] = earningsRes.data;
      }
      setEarnings(earningsData);
    } catch (error) {
      toast.error('Failed to fetch user details');
    } finally {
      setLoading(false);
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

  if (loading) {
    return (
      <div className="text-center py-12">
        <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <p className="text-muted-foreground">Loading user details...</p>
      </div>
    );
  }

  if (!user) return null;

  const currentEarnings = earnings[selectedPeriod];

  return (
    <div className="space-y-6" data-testid="user-detail-page">
      <div>
        <Button variant="ghost" onClick={() => navigate('/admin/users')} className="mb-4" data-testid="back-to-users-button">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Users
        </Button>
        <h2 className="text-3xl font-bold tracking-tight" style={{fontFamily: 'Manrope'}}>{user.username}</h2>
        <p className="text-muted-foreground mt-1">{user.email} • {user.phone}</p>
      </div>

      {/* User Info Card */}
      <Card>
        <CardHeader>
          <CardTitle>User Information</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <p className="text-sm text-muted-foreground mb-1">Role</p>
              <p className="font-medium">{user.role}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground mb-1">Full-time Salary</p>
              <p className="font-medium">₹{user.fulltime_salary}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground mb-1">Part-time Salary</p>
              <p className="font-medium">₹{user.parttime_salary}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground mb-1">Joined</p>
              <p className="font-medium">{format(new Date(user.created_at), 'MMM dd, yyyy')}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Earnings Card */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Earnings Summary</CardTitle>
            <Select value={selectedPeriod} onValueChange={setSelectedPeriod}>
              <SelectTrigger className="w-40" data-testid="period-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="7">Last 7 Days</SelectItem>
                <SelectItem value="30">Last 30 Days</SelectItem>
                <SelectItem value="365">Last 365 Days</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          {currentEarnings && (
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="p-4 rounded-lg bg-blue-50 border border-blue-200">
                <p className="text-sm text-blue-600 mb-1">Total Earnings</p>
                <p className="text-2xl font-bold text-blue-700">₹{currentEarnings.total_earnings.toLocaleString()}</p>
              </div>
              <div className="p-4 rounded-lg bg-green-50 border border-green-200">
                <p className="text-sm text-green-600 mb-1">Total Paid</p>
                <p className="text-2xl font-bold text-green-700">₹{currentEarnings.total_paid.toLocaleString()}</p>
              </div>
              <div className="p-4 rounded-lg bg-amber-50 border border-amber-200">
                <p className="text-sm text-amber-600 mb-1">Pending</p>
                <p className="text-2xl font-bold text-amber-700">₹{currentEarnings.pending.toLocaleString()}</p>
              </div>
              <div className="p-4 rounded-lg bg-purple-50 border border-purple-200">
                <p className="text-sm text-purple-600 mb-1">Attendance Days</p>
                <p className="text-2xl font-bold text-purple-700">{currentEarnings.attendance_count}</p>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Attendance Records */}
      <Card>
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
                  {attendance.slice(0, 20).map((record) => (
                    <tr key={record.attendance_id} className="border-b border-border/50 hover:bg-muted/50 transition-colors">
                      <td className="py-3 px-4">{format(new Date(record.date), 'MMM dd, yyyy')}</td>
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
    </div>
  );
};

export default UserDetailPage;
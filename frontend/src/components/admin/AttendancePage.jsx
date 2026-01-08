import { useState, useEffect } from 'react';
import { Button } from '../ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { CalendarCheck, Plus } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';
import { format } from 'date-fns';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const AttendancePage = () => {
  const [attendance, setAttendance] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showMarkModal, setShowMarkModal] = useState(false);
  const [attendanceForm, setAttendanceForm] = useState({
    user_id: '',
    date: new Date().toISOString().split('T')[0],
    attendance_type: 'present'
  });
  const [processing, setProcessing] = useState(false);
  const [filterUserId, setFilterUserId] = useState('');

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [attendanceRes, usersRes] = await Promise.all([
        axios.get(`${BACKEND_URL}/api/admin/attendance`, {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }),
        axios.get(`${BACKEND_URL}/api/admin/users`, {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        })
      ]);

      setAttendance(attendanceRes.data);
      setUsers(usersRes.data.filter(u => u.role === 'EMPLOYEE'));
    } catch (error) {
      toast.error('Failed to fetch attendance data');
    } finally {
      setLoading(false);
    }
  };

  const handleMarkAttendance = async (e) => {
    e.preventDefault();
    setProcessing(true);

    try {
      await axios.post(
        `${BACKEND_URL}/api/admin/attendance`,
        attendanceForm,
        {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );

      toast.success('Attendance marked successfully');
      setShowMarkModal(false);
      setAttendanceForm({
        user_id: '',
        date: new Date().toISOString().split('T')[0],
        attendance_type: 'present'
      });
      fetchData();
    } catch (error) {
      toast.error('Failed to mark attendance');
    } finally {
      setProcessing(false);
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

  const getUserName = (userId) => {
    const user = users.find(u => u.user_id === userId);
    return user ? user.username : userId;
  };

  const filteredAttendance = filterUserId
    ? attendance.filter(a => a.user_id === filterUserId)
    : attendance;

  if (loading) {
    return (
      <div className="text-center py-12 animate-fadeIn">
        <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <p className="text-muted-foreground">Loading attendance...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fadeIn" data-testid="attendance-page">
      <div className="flex items-center justify-between">
        <div className="animate-slideInLeft">
          <h2 className="text-3xl font-bold tracking-tight" style={{fontFamily: 'Manrope'}}>Attendance Management</h2>
          <p className="text-muted-foreground mt-1">Mark and track employee attendance</p>
        </div>
        <Button onClick={() => setShowMarkModal(true)} data-testid="mark-attendance-button" className="animate-slideInRight hover:scale-105 transition-transform">
          <Plus className="w-4 h-4 mr-2" />
          Mark Attendance
        </Button>
      </div>

      {/* Filter */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle>Filter Attendance</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex gap-4">
            <div className="flex-1">
              <Label>Filter by Employee</Label>
              <Select value={filterUserId} onValueChange={setFilterUserId}>
                <SelectTrigger data-testid="filter-user-select">
                  <SelectValue placeholder="All employees" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All employees</SelectItem>
                  {users.map((user) => (
                    <SelectItem key={user.user_id} value={user.user_id}>
                      {user.username}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Attendance Records */}
      <Card className="glass-card animate-slideUp">
        <CardHeader>
          <CardTitle>Attendance Records</CardTitle>
        </CardHeader>
        <CardContent>
          {filteredAttendance.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">
              No attendance records found
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">EMPLOYEE</th>
                    <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">DATE</th>
                    <th className="text-left py-3 px-4 font-medium text-sm text-muted-foreground">STATUS</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredAttendance.map((record, index) => (
                    <tr 
                      key={record.attendance_id} 
                      className="border-b border-border/50 hover:bg-muted/50 transition-all duration-200 animate-fadeIn"
                      style={{animationDelay: `${index * 50}ms`}}
                      data-testid={`attendance-row-${record.attendance_id}`}
                    >
                      <td className="py-3 px-4 font-medium">{getUserName(record.user_id)}</td>
                      <td className="py-3 px-4 text-muted-foreground">
                        {format(new Date(record.date), 'MMM dd, yyyy')}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium border transition-all hover:scale-105 ${getAttendanceBadge(record.attendance_type)}`}>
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

      {/* Mark Attendance Modal */}
      {showMarkModal && (
        <Dialog open={true} onOpenChange={setShowMarkModal}>
          <DialogContent className="glass-modal animate-scaleIn" data-testid="mark-attendance-modal">
            <DialogHeader>
              <DialogTitle>Mark Attendance</DialogTitle>
            </DialogHeader>

            <form onSubmit={handleMarkAttendance} className="space-y-4">
              <div>
                <Label htmlFor="user">Select Employee</Label>
                <Select
                  value={attendanceForm.user_id}
                  onValueChange={(value) => setAttendanceForm({ ...attendanceForm, user_id: value })}
                >
                  <SelectTrigger data-testid="attendance-user-select">
                    <SelectValue placeholder="Select employee" />
                  </SelectTrigger>
                  <SelectContent>
                    {users.map((user) => (
                      <SelectItem key={user.user_id} value={user.user_id}>
                        {user.username} ({user.email})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label htmlFor="date">Date</Label>
                <Input
                  id="date"
                  type="date"
                  data-testid="attendance-date-input"
                  value={attendanceForm.date}
                  onChange={(e) => setAttendanceForm({ ...attendanceForm, date: e.target.value })}
                  required
                />
              </div>

              <div>
                <Label htmlFor="type">Attendance Type</Label>
                <Select
                  value={attendanceForm.attendance_type}
                  onValueChange={(value) => setAttendanceForm({ ...attendanceForm, attendance_type: value })}
                >
                  <SelectTrigger data-testid="attendance-type-select">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="present">Present</SelectItem>
                    <SelectItem value="absent">Absent</SelectItem>
                    <SelectItem value="fulltime">Full-Time</SelectItem>
                    <SelectItem value="parttime">Part-Time</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-xs text-muted-foreground mt-1">
                  Full-Time/Part-Time will calculate earnings based on salary settings
                </p>
              </div>

              <div className="flex justify-end gap-3 pt-4">
                <Button type="button" variant="outline" onClick={() => setShowMarkModal(false)} data-testid="attendance-cancel-button">
                  Cancel
                </Button>
                <Button type="submit" disabled={processing || !attendanceForm.user_id} data-testid="attendance-submit-button" className="hover:scale-105 transition-transform">
                  {processing ? 'Marking...' : 'Mark Attendance'}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
};

export default AttendancePage;
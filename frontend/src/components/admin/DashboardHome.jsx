import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Users, DollarSign, TrendingUp, TrendingDown } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const DashboardHome = () => {
  const [stats, setStats] = useState({
    totalUsers: 0,
    totalPaid: 0,
    totalPending: 0,
    totalEarnings: 0
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const [usersRes, reportsRes] = await Promise.all([
        axios.get(`${BACKEND_URL}/api/admin/users`, {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }),
        axios.get(`${BACKEND_URL}/api/admin/reports/summary`, {
          withCredentials: true,
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        })
      ]);

      setStats({
        totalUsers: usersRes.data.length,
        totalPaid: reportsRes.data.total_paid,
        totalPending: reportsRes.data.total_pending,
        totalEarnings: reportsRes.data.total_earnings
      });
    } catch (error) {
      toast.error('Failed to fetch dashboard stats');
    } finally {
      setLoading(false);
    }
  };

  const statCards = [
    {
      title: 'Total Users',
      value: stats.totalUsers,
      icon: Users,
      color: 'text-blue-600',
      bgColor: 'bg-blue-50',
      testId: 'stat-total-users'
    },
    {
      title: 'Total Paid',
      value: `₹${stats.totalPaid.toLocaleString()}`,
      icon: TrendingUp,
      color: 'text-green-600',
      bgColor: 'bg-green-50',
      testId: 'stat-total-paid'
    },
    {
      title: 'Total Pending',
      value: `₹${stats.totalPending.toLocaleString()}`,
      icon: TrendingDown,
      color: 'text-amber-600',
      bgColor: 'bg-amber-50',
      testId: 'stat-total-pending'
    },
    {
      title: 'Total Earnings',
      value: `₹${stats.totalEarnings.toLocaleString()}`,
      icon: DollarSign,
      color: 'text-emerald-600',
      bgColor: 'bg-emerald-50',
      testId: 'stat-total-earnings'
    }
  ];

  if (loading) {
    return (
      <div className="text-center py-12">
        <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <p className="text-muted-foreground">Loading dashboard...</p>
      </div>
    );
  }

  return (
    <div className="space-y-8 animate-fadeIn" data-testid="dashboard-home">
      <div className="animate-slideInLeft">
        <h2 className="text-3xl font-bold tracking-tight mb-2" style={{fontFamily: 'Manrope'}}>Dashboard Overview</h2>
        <p className="text-muted-foreground">Welcome back! Here's what's happening today.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {statCards.map((stat, index) => {
          const Icon = stat.icon;
          return (
            <Card 
              key={stat.title} 
              className="glass-card hover:shadow-lg hover:scale-105 transition-all duration-300 animate-slideUp" 
              style={{animationDelay: `${index * 100}ms`}}
              data-testid={stat.testId}
            >
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground mb-1">{stat.title}</p>
                    <h3 className="text-2xl font-bold" style={{fontFamily: 'Manrope'}}>{stat.value}</h3>
                  </div>
                  <div className={`p-3 rounded-xl ${stat.bgColor} transition-transform hover:rotate-12`}>
                    <Icon className={`w-6 h-6 ${stat.color}`} />
                  </div>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
};

export default DashboardHome;
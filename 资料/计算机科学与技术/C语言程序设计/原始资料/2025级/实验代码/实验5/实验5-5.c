#include <stdio.h>

double Hermite(double x,int n);

int main()
{
	double x,a;
	int n,i;
	printf("请输入x和n（先输入x换行后再输入n）\n");
	scanf("%lf%d",&x,&n);
	for(i=0;i<=n;i++){
		a=Hermite(x,i);
		printf("H(%d,%.2f)=%.2f\n",i,x,a);
	}
	return 0;
}

double Hermite(double x,int n)
{
	double a=1,b=2*x,c;
	if(n==0){
		c=a;
	}else if(n==1){
		c=b;
	}else{
		c=2*x*Hermite(x,n-1)-2*(double)(n-1)*Hermite(x,n-2);
	}
	return c;
}

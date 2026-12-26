#include <stdio.h>
#include <math.h>

void input (int a[],int n);
double aver(int a[],int n);
double stddev(int a[],int n);

void input (int a[],int n){
	int i=0;
	printf("请依次输入数组中的元素：\n");
	for(i=0;i<n;i++){
		scanf("%d",&a[i]);
	}
}

double aver(int a[],int n){
	int i=0;
	double m,sum=0;
	for(i=0;i<n;i++){
		sum+=a[i];
	}
	m=sum/(double)n;
	return m;
}

double stddev(int a[],int n){
	double m,d;
	m=aver(a,n);
	int i=0;
	for(i=0;i<n;i++){
		d+=(a[i]-m)*(a[i]-m);
	}
	d=d/(double)n;
	d=sqrt(d);
	return d;
}

int main(){
	int a[100];
	int n;
	double d;
	printf("请输入共有几个数：");
	scanf("%d",&n);
	printf("\n");
	input(a,n);
	d=stddev(a,n);
	printf("The Standard Deviation is:%f\n",d);
	return 0;
}

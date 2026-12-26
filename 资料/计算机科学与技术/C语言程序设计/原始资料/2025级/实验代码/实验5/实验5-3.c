#include <stdio.h>
int fact(int n);
int com(int m,int r);

int fact(int n){
	int i=1,sum=1;
	for(i=1;i<=n;i++){
		sum=sum*i;
	}
	return sum;
}

int com(int m,int r){
	int x,y,z,c;
	x=fact(m);
	y=fact(r);
	z=fact(m-r);
	c=x/(y*z);
	return c;
} 

int main()
{
	int m,n,t;
	m=com(4,2);
	n=com(6,4);
	t=com(8,7);
	printf("C(4,2)=%d\n",m);
	printf("C(6,4)=%d\n",n);
	printf("C(8,7)=%d\n",t);
	return 0;
}

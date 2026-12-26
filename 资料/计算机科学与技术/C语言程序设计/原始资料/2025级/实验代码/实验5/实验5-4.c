#include <stdio.h>

int gcd(int x,int y);

int main()
{
	int m,n,x;
	printf("请任意输入两个正整数：\n");
	scanf("%d%d",&m,&n);
	x=gcd(m,n);
	printf("The answer is: %d",x);
	return 0;
}

int gcd(int x,int y){
	int r,t;
	if(x>y){
		t=0;
	}else{
		t=x;
		x=y;
		y=t;
	}
	while (y!=0)
	{
		r=x%y;
		x=y;
		y=r;
	}
	return x;
}

#include <stdio.h>
int main()
{
	int num=100;
	int a,b,c,x;
	x=num;
	for(num=100;num<=999;num++){
		x=num;
		c=x%10;
		b=(x/10)%10;
		a=x/100;
		if(num==a*a*a+b*b*b+c*c*c){
			printf("%d ",num);
		}
	}
	return 0;
}

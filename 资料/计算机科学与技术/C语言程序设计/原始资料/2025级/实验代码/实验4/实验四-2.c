#include <stdio.h>
int main()
{
	int a=1,b=1;
	int c;
	double sum=0,i=1;
	for(i=1;i<=20;i++){
		sum=sum+(double)b/a;
		c=b;
		b=a+b;
		a=c;
	}
	printf("result:%f",sum);
	return 0;
}

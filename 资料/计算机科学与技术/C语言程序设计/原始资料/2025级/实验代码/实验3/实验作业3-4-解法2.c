#include <stdio.h>

int main()
{
	int n=1,sum=0;
	for(n=1;n<=100;n=n+2){
		sum=sum+n;
	}
	printf("100以内奇数和为%d",sum);
	return 0; 
}

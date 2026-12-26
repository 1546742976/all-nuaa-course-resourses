#include <stdio.h>
int main()
{
	int i=3,t=1;
	int x,number;
	for(i=3;i<=599;i+=3){
		number=i;
		while(number>0){
			x=number%10;
			if(x==5){
				printf("%d  ",i);
				if(t%8==0 && t>=8){
					printf("\n");
				}
				t=t+1;
				break;
			}
			number=number/10;
		}
	}
	printf("\n%d",t-1);
	return 0;
}
